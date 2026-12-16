"""
This class reads all files found in the given hdl-file-list.
Each HDL file is modified and stored in a new file:
At each entity the output ports are converted into buffer ports (to be able to read them).
For each port- and signal-slice a toggle-counter is added.
For each toggle-counter a process is added which detects the simulation end and reports the toggle-counter value.
A new package with a package signal is added and used at each module to communicate and detect the simulation end.
The hdl-file-list is modified to contain the new HDL file names.
"""

import re

from codegen import hdl_generate_toggle_stat_modify_hdl, hdl_generate_toggle_stat_modules_dict
from hdl_parser import vhdl_parsing


class GenerateToggleStat:
    """This class creates new HDL files which contain additional commands for generating flipflop statistics."""

    # Structure of GenerateToggleStat:
    #               _extract_range_from_signal_declaration(signal_name, signal_type, signal_range, signal_constraint)
    #                                    |
    #                                store signal name in name_and_range_list
    #                                    |               \
    #                     Check:      user datatype       standard data type
    #                                    |                => Add range to name_and_range_list
    #                                    V
    #    |--------------->   _analyze_type_declaration_of_signal(signal_name, signal_type, signal_range)
    #    |                      get type declaration
    #    |                   /           |                  \
    #    |                  /            |                   \
    #    |   Check:    array           record            enumeration
    #    |               |               |                     \
    #    |    modify type declaration    |                      \
    #    |       (if necessary)          |                       \
    #    |               |               V                        V
    #    |               |         _analyze_record()          _analyze_enumeration()
    #    |               |               |                            => Add values to name_and_range_list
    #    |               |      In a loop over all record slices:
    #    |               |       determine combined signal- and slice-name, slice-type, slice-range
    #    |                \      Add slice name to name_and_range_list
    #    |                 \     (new parameter signal_range is always "")
    #    |                  \            |
    #    |                   \           |
    #    |                    \          |
    #    |                     V         V
    #    |                  _extract_range_from_subtype(signal_name, signal_range, subtype_name, subtype_range)
    #    |                               |           \
    #    |                        user datatype    standard data type with range => Add range to name_and_range_list
    #    |                               |
    #    |                        Add range to name_and_range_list
    #    |                               |
    #    ---------------------------------

    def __init__(self, hdl_file_list_name, hdl_file_list, generate_path):
        packages_dict, modules_dict = hdl_generate_toggle_stat_modules_dict.fill_dicts(hdl_file_list)
        pkg_type_names, pkg_type_declarations = self._create_pkg_lists_from(packages_dict)
        new_file_names = self._create_hdl_files_with_toggle_stat(modules_dict, pkg_type_names, pkg_type_declarations)
        self._create_vhdl_package_for_toggle_stat(generate_path)
        self._modify_hdl_file_list(hdl_file_list_name, new_file_names, generate_path)

    def _create_hdl_files_with_toggle_stat(self, modules_dict, pkg_type_names, pkg_type_declarations):
        new_file_names = []
        for library in modules_dict:
            for entity in modules_dict[library]:
                # print("Processing entity:", entity)
                new_file_names_for_module = self._extend_hdl_code_with_toggle_stat(
                    modules_dict[library][entity], pkg_type_names, pkg_type_declarations
                )
                new_file_names.extend(new_file_names_for_module)
        return new_file_names

    def _create_vhdl_package_for_toggle_stat(self, generate_path):
        with open(generate_path + "/toggle_stat_pack.vhd", "w") as f:
            pack = "library ieee;\n"
            pack += "use ieee.std_logic_1164.all;\n\n"
            pack += "package toggle_stat_pkg is\n"
            pack += "    signal sim_end : std_logic;\n"
            pack += "end toggle_stat_pkg;\n"
            f.write(pack)

    def _extend_hdl_code_with_toggle_stat(self, module_dict, pkg_type_names, pkg_type_declarations):
        self.all_type_names, self.all_type_declarations = self._create_type_lists_from(
            module_dict, pkg_type_names, pkg_type_declarations
        )
        names_list = module_dict["signal_names"] + module_dict["port_names"]
        types_list = module_dict["signal_types"] + module_dict["port_types"]
        range_list = module_dict["signal_ranges"] + module_dict["port_ranges"]
        kinds_list = module_dict["signal_names_kind"] + ["signal" for _ in module_dict["port_names"]]
        cstrs_list = module_dict["signal_constraints"] + module_dict["port_constraints"]
        self.all_name_and_range_lists = []
        for index in range(len(names_list)):
            if kinds_list[index] != "signal":
                continue
            self._extract_range_from_signal_declaration(
                names_list[index], types_list[index], range_list[index], cstrs_list[index]
            )
        modifyhdl_ref = hdl_generate_toggle_stat_modify_hdl.ModifyHdl(module_dict, self.all_name_and_range_lists)
        return modifyhdl_ref.get_new_file_names()

    def _extract_range_from_signal_declaration(self, signal_name, signal_type, signal_range, signal_constraint):
        self.name_and_range_list = [signal_name]  # Storage for all expanded signal names and signal ranges
        self.record_slices_with_range_def = []  # Storage for names of unconstraint record slices
        self.record_slices_range_defs = []  # Storage for constraints of unconstraints record slices
        standard_type = signal_type not in self.all_type_names
        if standard_type and signal_range == "":
            # standard type: bit, std_logic, integer, etc. with no range
            pass
        elif standard_type and signal_range.startswith("range "):
            # standard scalar type: natural or integer with limited range
            pass
        elif standard_type:  # Standard datatype with range
            self.name_and_range_list[-1] += signal_range
        else:  # User datatype
            if signal_constraint != "":
                self._initialize_record_slices_range_defs(signal_name, signal_constraint)
                # print("record slice names:", self.record_slices_with_range_def)
                # print("record slice ranges:", self.record_slices_range_defs)
            self._analyze_type_declaration_of_signal(signal_name, signal_type, signal_range)
        self.all_name_and_range_lists.append(self.name_and_range_list)
        # print("self.name_and_range_list:", self.name_and_range_list)

    def _analyze_type_declaration_of_signal(self, signal_name, signal_type, signal_range):
        type_declaration = self._get_type_declaration(signal_type, signal_range)
        if not type_declaration:  # needed for wrong HDL
            return
        if type_declaration[3] == "array":
            if " range " in type_declaration[4]:
                # Replace undefined range in the type declaration with the signal's range
                type_declaration = self._move_signal_range_into_type_declaration(type_declaration, signal_range)
            if type_declaration[7] == ";":  # The sub_type_range may be defined in the signal_range
                type_declaration = self._move_subrange(type_declaration)
            self._extract_range_from_subtype(
                signal_name,
                type_declaration[4],  # Range of the signal
                type_declaration[6],  # Type of the array elements
                type_declaration[7],  # Range of the array elements
            )
        elif type_declaration[3] in ["integer", "natural", "positive", "negative"]:  # Constrained standard types
            pass  # no range must be added to the entry in self.name_and_range
        elif type_declaration[3] == "record":
            self._analyze_record(signal_name, type_declaration)
        elif type_declaration[3] == "(":
            self._analyze_enumeration(type_declaration)
        else:
            print("unknown type in type_declaration:", type_declaration)

    def _extract_range_from_subtype(self, signal_name, signal_range, signal_sub_type, signal_sub_type_range):
        if signal_sub_type not in self.all_type_names and not signal_sub_type_range and not signal_range:
            # Standard type without range
            return
        if signal_sub_type not in self.all_type_names:  # Standard datatype with range
            if signal_range == "":
                self.name_and_range_list[-1] += signal_sub_type_range
            elif (
                signal_sub_type_range == ""
                or signal_sub_type_range == "range"  # subtype is something like natural with limited range.
            ):
                self.name_and_range_list[-1] += signal_range
            else:
                self.name_and_range_list[-1] += signal_range + signal_sub_type_range
            return
        # User datatype
        self.name_and_range_list[-1] += signal_range  # signal_range may be ""
        self._analyze_type_declaration_of_signal(signal_name, signal_sub_type, signal_sub_type_range)

    def _analyze_record(self, signal_name, type_declaration):
        this_record_name = self.name_and_range_list[-1]
        signal_definitions = self._convert_slice_definitions_into_signal_definitions(type_declaration)
        vhdl_parser_object = vhdl_parsing.VhdlParser(
            signal_definitions, "architecture_declarative_region", parse_big_files=True
        )
        slice_names = vhdl_parser_object.parse_result["signal_constant_variable_names"]
        for index in range(len(slice_names)):
            slice_name = vhdl_parser_object.parse_result["signal_constant_variable_names"][index]
            slice_type = vhdl_parser_object.parse_result["signal_constant_variable_types"][index]
            slice_rnge = vhdl_parser_object.parse_result["signal_constant_variable_ranges"][index]
            if slice_rnge == "" and f"{signal_name}.{slice_name}" in self.record_slices_with_range_def:
                slice_rnge = self.record_slices_range_defs[
                    self.record_slices_with_range_def.index(f"{signal_name}.{slice_name}")
                ]
            self.name_and_range_list[-1] += "." + slice_name
            record_range = ""  # A record type does not have a range.
            self._extract_range_from_subtype(f"{signal_name}.{slice_name}", record_range, slice_type, slice_rnge)
            last_slice = index == len(slice_names) - 1
            if not last_slice:
                self.name_and_range_list.append(this_record_name)

    def _analyze_enumeration(self, type_declaration):
        values = []
        for index in range(4, len(type_declaration)):
            if type_declaration[index] == ")":
                break
            if type_declaration[index] != ",":
                values.append(type_declaration[index])
        slice_name = self.name_and_range_list[-1]
        for index, value in enumerate(values):
            self.name_and_range_list[-1] += ":" + value
            if index != len(values) - 1:
                self.name_and_range_list.append(slice_name)

    def _get_type_declaration(self, signal_type, signal_range):
        for type_declaration in self.all_type_declarations:
            if type_declaration[1] == signal_type:
                copy_of_type_declaration = type_declaration.copy()
                if type_declaration[4] == "range_from_signal":
                    copy_of_type_declaration[4] = signal_range
                return copy_of_type_declaration
        return []

    def _convert_slice_definitions_into_signal_definitions(self, type_declaration):
        signal_declaration = []
        for i, word in enumerate(type_declaration):
            if i < 4:
                continue
            if i == 4:
                signal_declaration.append("signal")
            if word == "end":
                break
            signal_declaration.append(word)
            if type_declaration[i] == ";":
                signal_declaration.append("signal")
        return " ".join(signal_declaration)

    def _initialize_record_slices_range_defs(self, signal_name, signal_cnstr):
        slice_names = []
        slice_ranges = []
        signal_cnstr = re.sub(r"^\s*\(", "", signal_cnstr)  # remove leading opening parenthesis
        signal_cnstr = re.sub(r"\(", " ( ", signal_cnstr)
        signal_cnstr = re.sub(r"\)", " ) ", signal_cnstr)
        list_of_constraints = signal_cnstr.split(",")
        for constraints in list_of_constraints:
            constraints = constraints.split(" ")
            for index, element in enumerate(constraints):
                if element in ("downto", "to"):
                    range_middle = index
                    break
            number_of_closing_brackets = 0
            for index in range(range_middle, len(constraints)):
                if constraints[index] == "(":
                    number_of_closing_brackets -= 1
                elif constraints[index] == ")":
                    number_of_closing_brackets += 1
                if number_of_closing_brackets == 1:
                    range_end_index = index
                    break
            number_of_opening_brackets = 0
            for index in range(range_middle, -1, -1):
                if constraints[index] == ")":
                    number_of_opening_brackets -= 1
                elif constraints[index] == "(":
                    number_of_opening_brackets += 1
                if number_of_opening_brackets == 1:
                    range_start_index = index
                    break
            range_string = " ".join(constraints[range_start_index : range_end_index + 1])
            slice_ranges.append(range_string)
            slice_name = "".join(constraints[:range_start_index])
            slice_name = re.sub(r"\(", ".", slice_name)
            slice_name = signal_name + "." + slice_name
            slice_names.append(slice_name)
        self.record_slices_with_range_def = slice_names
        self.record_slices_range_defs = slice_ranges
        return

    def _move_subrange(self, type_declaration):
        signal_range = type_declaration[4]
        end_index = 0
        for index, char in enumerate(type_declaration[4]):  # analyze signal_range
            if char == ")":
                end_index = index
                break
        if end_index != 0:
            type_declaration[4] = signal_range[0 : end_index + 1]
            type_declaration[7] = signal_range[end_index + 1 :] if end_index + 1 < len(signal_range) else ""
        return type_declaration

    def _create_pkg_lists_from(self, packages_dict):
        # Copy all type names an type declarations from all libraries and all packages into two lists.
        # There is no check for duplicate type declarations across different libraries or packages,
        # as having identical type-names in different libraries or packages is not a common design style.
        pkg_type_names = []
        pkg_type_declarations = []
        for library in packages_dict:
            for pkg_name in packages_dict[library]:
                for type_declaration in packages_dict[library][pkg_name]:
                    pkg_type_declarations.append(type_declaration)
                    pkg_type_names.append(type_declaration[1])
        return pkg_type_names, pkg_type_declarations

    def _create_type_lists_from(self, module_dict, pkg_type_names, pkg_type_declarations):
        module_type_names, module_type_declarations = self._create_module_lists_from(module_dict)
        all_type_names = pkg_type_names + module_type_names
        all_type_declarations = pkg_type_declarations + module_type_declarations
        return all_type_names, all_type_declarations

    def _create_module_lists_from(self, single_module_dict):
        module_type_names = []
        module_type_declarations = []
        for type_declaration in single_module_dict["architecture_type_declarations"]:
            module_type_names.append(type_declaration[1])
            if type_declaration[3] == "(":  # Enumeration type
                module_type_declarations.append(type_declaration)
            else:
                module_type_declarations.append(hdl_generate_toggle_stat_modules_dict.combine_ranges(type_declaration))
        return module_type_names, module_type_declarations

    def _move_signal_range_into_type_declaration(self, type_declaration, signal_range):
        new_type_declaration = type_declaration[:4]
        new_type_declaration.append(signal_range)
        new_type_declaration += type_declaration[type_declaration.index("of") :]
        return new_type_declaration

    def _modify_hdl_file_list(self, hdl_file_list_name, new_file_names, generate_path):
        if "/" in generate_path:
            generate_path += "/"
        else:
            generate_path += "\\"
        hdl_file_list_for_toggle_stat = "lib: work\n" + generate_path + "toggle_stat_pack.vhd\n"
        with open(hdl_file_list_name, encoding="utf-8") as fileobject:
            hdl_file_list_for_toggle_stat += fileobject.read()
        for filename_to_be_changed_pair in new_file_names:
            old_file_name = filename_to_be_changed_pair[0]
            new_file_name = filename_to_be_changed_pair[1]
            hdl_file_list_for_toggle_stat = re.sub(old_file_name, new_file_name, hdl_file_list_for_toggle_stat)
        with open(hdl_file_list_name, "w", encoding="utf-8") as fileobject:
            fileobject.write(hdl_file_list_for_toggle_stat)
