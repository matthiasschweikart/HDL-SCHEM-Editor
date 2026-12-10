import re
from tkinter import messagebox

from hdl_parser import vhdl_parsing


def fill_dicts(hdl_file_list):
    modules_dict = {}
    type_dict = {}
    for file_name in hdl_file_list:
        if "lib:" in file_name:
            library = re.sub(r"lib:\s*", "", file_name).strip()
            if library not in modules_dict:
                modules_dict[library] = {}
        else:
            hdl = _get_hdl(file_name)
            if file_name.endswith(".vhd") or file_name.endswith(".vhdl"):  # external VHDL could use ".vhdl"
                vhdl_parser_object = vhdl_parsing.VhdlParser(hdl, "entity_context", parse_big_files=True)
                package_name = vhdl_parser_object.get("package_name")
                entity_name = vhdl_parser_object.get("entity_name")
                architecture_name = vhdl_parser_object.get("architecture_name")
            if package_name != "":  # The package file is not allowed to contain an entity or architecture.
                _add_package_to_type_dict(type_dict, library, package_name, vhdl_parser_object)
            elif entity_name != "" and architecture_name == "":
                _add_entity_to_module_dict(modules_dict, library, entity_name, vhdl_parser_object, file_name, hdl)
            elif entity_name == "" and architecture_name != "":
                _add_architecture_to_module_dict(modules_dict, library, vhdl_parser_object, file_name, hdl)
            elif entity_name != "" and architecture_name != "":
                _add_module_to_module_dict(modules_dict, library, entity_name, vhdl_parser_object, file_name, hdl)
            else:
                messagebox.showerror("Error", "File does not contain a recognizable VHDL construct.")
    return type_dict, modules_dict


def _get_hdl(filename):
    with open(filename, encoding="utf-8") as fileobject:
        data_read = fileobject.read()
    return data_read


def _add_package_to_type_dict(type_dict, library, package_name, vhdl_parser_object):
    if library not in type_dict:
        type_dict[library] = {}
    elif package_name in type_dict[library]:
        messagebox.showerror("Error", f"Package '{package_name}' already exists in library '{library}' and is ignored.")
        return
    type_declarations = vhdl_parser_object.get("architecture_type_declarations")
    # Eliminate "range <>":
    for index, entry in enumerate(type_declarations):  # Check each single type declaration
        if entry[3] == "array" and entry[6] == "range":  # something like "(natural range <>)"
            new_entry = entry[:4]
            new_entry += ["range_from_signal"]
            new_entry += entry[entry.index("of") :]
            type_declarations[index] = new_entry
    # Combine ranges to one entry in the type declarations:
    for decl_index, type_declaration in enumerate(type_declarations):  # Check each single type declaration
        type_declarations[decl_index] = combine_ranges(type_declaration)
    # print("Type declarations combined:", package_name, type_declarations)
    type_dict[library][package_name] = type_declarations


def combine_ranges(type_declaration):
    new_range = ""
    new_type_declaration = []
    for word_index in range(len(type_declaration)):
        if new_range == "":
            if type_declaration[word_index] == "(":
                new_range = type_declaration[word_index]
            else:
                new_type_declaration.append(type_declaration[word_index])
        else:
            new_range += " " + type_declaration[word_index]
            if type_declaration[word_index] == ")":
                new_type_declaration.append(new_range)
                new_range = ""
    return new_type_declaration


def _add_entity_to_module_dict(modules_dict, library, entity_name, vhdl_parser_object, file_name, hdl):
    if entity_name not in modules_dict[library]:
        modules_dict[library][entity_name] = {}
    elif entity_name in modules_dict[library]:
        messagebox.showerror("Error", f"Entity '{entity_name}' already exists in library '{library}' and is ignored.")
        return
    modules_dict[library][entity_name].update(
        {
            "entity_file_name": file_name,
            "entity_hdl": hdl,
            "entity_name": vhdl_parser_object.parse_result["entity_name"],
            "entity_package_name": vhdl_parser_object.parse_result["entity_package_name"],
            "port_names": vhdl_parser_object.parse_result["port_interface_names"],
            "port_directions": vhdl_parser_object.parse_result["port_interface_direction"],
            "port_direction_positions": vhdl_parser_object.parse_result["port_interface_direction_positions"],
            "port_types": vhdl_parser_object.parse_result["port_interface_types"],
            "port_ranges": vhdl_parser_object.parse_result["port_interface_ranges"],
            "port_constraints": vhdl_parser_object.parse_result["port_interface_constraints"],
        }
    )


def _add_architecture_to_module_dict(modules_dict, library, vhdl_parser_object, file_name, hdl):
    entity_name_used_in_architecture = vhdl_parser_object.get("entity_name_used_in_architecture")
    if entity_name_used_in_architecture not in modules_dict[library]:
        print("erzeuge leeren dict für module", entity_name_used_in_architecture)
        modules_dict[library][entity_name_used_in_architecture] = {}
    modules_dict[library][entity_name_used_in_architecture].update(
        {
            "architecture_file_name": file_name,
            "architecture_hdl": hdl,
            "architecture_package_name": vhdl_parser_object.get("architecture_package_name"),
            "architecture_type_declarations": vhdl_parser_object.parse_result["architecture_type_declarations"],
            "signal_names": vhdl_parser_object.parse_result["signal_constant_variable_names"],
            "signal_names_kind": vhdl_parser_object.parse_result["signal_constant_variable_names_kind"],
            "signal_types": vhdl_parser_object.parse_result["signal_constant_variable_types"],
            "signal_ranges": vhdl_parser_object.parse_result["signal_constant_variable_ranges"],
            "signal_constraints": vhdl_parser_object.parse_result["signal_constant_variable_constraints"],
            "additional_declarations_insertion_point": vhdl_parser_object.parse_result[
                "additional_declarations_insertion_point"
            ],
            "additional_code_insertion_point": vhdl_parser_object.parse_result["additional_code_insertion_point"],
        }
    )


def _add_module_to_module_dict(modules_dict, library, entity_name, vhdl_parser_object, file_name, hdl):
    _add_entity_to_module_dict(modules_dict, library, entity_name, vhdl_parser_object, file_name, hdl)
    entity_name_2 = vhdl_parser_object.get("entity_name_used_in_architecture")
    if entity_name != entity_name_2:
        messagebox.showerror(
            "Error:",
            f"Entity name '{entity_name}' and entity used in architecture '{entity_name_2}' do not match",
        )
        return
    _add_architecture_to_module_dict(modules_dict, library, vhdl_parser_object, file_name, hdl)
