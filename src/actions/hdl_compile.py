"""
This class is executed when the user starts the compile of a flat or hierarchical design.
If the design is hierarchical, then first a file named hdl_file_list.txt file is generated,
from which the compile command (provided by the user) can extract the names of all the files
which have to be compiled.
If the design is flat, then the user can provide the filenames of all the files, which
have to be compiled, in the compile command.
If the parameter flipflop_stat is true, then the class GenerateFlipflopStat is used to create
new HDL-files and a modified hdl-file-list. When the simulation runs, the messages regarding
the flipflop statistic are stored in a file and are not shown at STDOUT.
From these messages a statistic table is generated and printed at STDOUT.
"""

import os
import re
import shlex
import subprocess
from datetime import datetime
from threading import Thread
from tkinter import messagebox

from codegen import hdl_create_file_list, hdl_generate_flipflop_stat, hdl_generate_functions, hdl_generate_toggle_stat
from gui import notebook_log_tab, notebook_top


class CompileHDL:
    """This class is executed when the user starts the compile of a flat or hierarchical design."""

    def __init__(
        self,
        window,
        notebook: notebook_top.NotebookTop,
        log_tab: notebook_log_tab.NotebookLogTab,
        design,  #: design_data.DesignData,
        compile_through_hierarchy,
        flipflop_stat,
        toggle_stat,
    ):
        self.window = window
        self.compile_through_hierarchy = compile_through_hierarchy
        self.design = design
        self.log_tab = log_tab
        self.run_compile = True
        self.start_time = None
        if (
            self._change_directory_to_working_directory_is_not_possible()
            or self._hdl_is_not_up_to_date()
            or self._design_changes_are_not_saved()
        ):
            return
        notebook.show_tab("Messages")
        self._put_header_in_message_tab()
        if self.compile_through_hierarchy or flipflop_stat or toggle_stat:
            hdl_file_list_creator = hdl_create_file_list.HdlCreateFileList(self, window, self.log_tab)
            if flipflop_stat:
                hdl_file_list_name, hdl_file_list = hdl_file_list_creator.get_hdl_file_list()
                hdl_generate_flipflop_stat.GenerateFlipflopStat(hdl_file_list_name, hdl_file_list)
            if toggle_stat:
                hdl_file_list_name, hdl_file_list = hdl_file_list_creator.get_hdl_file_list()
                hdl_generate_toggle_stat.GenerateToggleStat(
                    hdl_file_list_name, hdl_file_list, self.design.get_generate_path_value()
                )
        if self.run_compile:  # Can be set to False by HdlCreateFileList.
            commands = self._get_commands_as_list()
            # Run the commands in a asynchronous task, so that the GUI remains responsive:
            runjob = Thread(target=self._run_commands, args=[commands, flipflop_stat, toggle_stat])
            runjob.start()

    def _hdl_is_not_up_to_date(self):
        if self.design.get_language() != "VHDL":
            hdlfilename = self.design.get_generate_path_value() + "/" + self.design.get_module_name() + ".v"
            hdlfilename_architecture = None
        else:
            if self.design.get_number_of_files() == 1:
                hdlfilename = self.design.get_generate_path_value() + "/" + self.design.get_module_name() + ".vhd"
                hdlfilename_architecture = None
            else:
                hdlfilename = self.design.get_generate_path_value() + "/" + self.design.get_module_name() + "_e.vhd"
                hdlfilename_architecture = (
                    self.design.get_generate_path_value()
                    + "/"
                    + self.design.get_module_name()
                    + "_"
                    + self.design.get_architecture_name()
                    + ".vhd"
                )
        return hdl_generate_functions.HdlGenerateFunctions.hdl_must_be_generated(
            self.design.get_path_name(), hdlfilename, hdlfilename_architecture, show_message=True
        )

    def _design_changes_are_not_saved(self):
        if self.window.title().endswith("*"):
            messagebox.showerror(
                "Error in HDL-SCHEM-Editor",
                "The design was modified.\nHDL must be generated again before compile can run.",
            )
            return True
        return False

    def _get_commands_as_list(self):
        if self.compile_through_hierarchy:
            compile_command = self.design.get_compile_hierarchy_cmd()
            message_for_error = (
                "The compile through hierarchy command is not specified.\nSpecify it in the Control-Tab."
            )
        else:
            compile_command = self.design.get_compile_cmd()
            message_for_error = (
                "The compile command for a single module is not specified.\nSpecify it in the Control-Tab."
            )
        if compile_command == "" or compile_command.isspace():
            messagebox.showerror("Error in HDL-SCHEM-Editor", message_for_error)
        return compile_command.split(";")

    def _change_directory_to_working_directory_is_not_possible(self):
        working_directory = self.window.design.get_working_directory()
        module_name = self.window.design.get_module_name()
        if working_directory == "" or working_directory.isspace():
            # The user does not use the working_directory, so no "change directory" command is used and
            # all the results are placed in the current directory.
            return False
        if not os.path.isdir(working_directory):
            os.mkdir(working_directory)
        working_directory_with_module = working_directory + "/" + module_name
        if not os.path.isdir(working_directory_with_module):
            if os.path.isfile(working_directory_with_module):
                messagebox.showerror(
                    "Error in HDL-SCHEM-Editor",
                    "Could not create working directory:\n"
                    + working_directory_with_module
                    + " as there is already a file with the same name.",
                )
                return True
            else:
                os.mkdir(working_directory_with_module)
        try:
            os.chdir(working_directory_with_module)
            return False
        except FileNotFoundError:
            messagebox.showerror(
                "Error in HDL-SCHEM-Editor",
                "Could not change to working directory:\n" + working_directory_with_module,
            )
            return True

    def _put_header_in_message_tab(self):
        self.log_tab.insert_line_in_log(
            "\n+++++++++++++++++++++++++++++++++ "
            + datetime.today().ctime()
            + " ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++\n",
            state_after_insert="disabled",
        )
        self.start_time = datetime.now()
        self.log_tab.insert_line_in_log(
            "Working Directory: " + self.window.design.get_working_directory() + "\n", state_after_insert="disabled"
        )

    def _run_commands(self, commands, flipflop_stat, toggle_stat):
        self.window.config(cursor="watch")
        for command in commands:
            success = self._execute(command, flipflop_stat, toggle_stat)
            if not success:
                break
        end_time = datetime.now()
        self.log_tab.insert_line_in_log(
            "Finished user commands from Control-Tab after " + str(end_time - self.start_time) + ".\n",
            state_after_insert="disabled",
        )
        self.window.config(cursor="arrow")

    def _execute(self, command, flipflop_stat, toggle_stat):
        command_array = shlex.split(command)  # Does not split quoted sub-strings with blanks.
        self._replace_variables(command_array)
        if not command_array:
            return False
        for command_part in command_array:
            self.log_tab.insert_line_in_log(command_part + " ", state_after_insert="disabled")
        self.log_tab.insert_line_in_log("\n", state_after_insert="disabled")
        flipflop_stat_list = []
        toggle_stat_list = []
        try:
            process = subprocess.Popen(
                command_array,
                text=True,  # Decoding is done by Popen.
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            self.log_tab.activate_kill_button(process)
            for line in process.stdout:  # Terminates when process.stdout is closed.
                if flipflop_stat and "flipflop_statistics for instance" in line:
                    flipflop_stat_list.append(line)
                elif toggle_stat and "toggle_statistics for instance" in line:
                    # Handle toggle statistics if needed
                    toggle_stat_list.append(line)
                elif line != "\n":  # VHDL report-statements cause empty lines which mess up the protocol.
                    # print("line =", line)
                    self.log_tab.insert_line_in_log(line, state_after_insert="disabled")
            self.log_tab.deactivate_kill_button()
        except FileNotFoundError:
            command_string = ""
            for word in command_array:
                command_string += word + " "
            messagebox.showerror(
                "Error in HDL-SCHEM-Editor", "FileNotFoundError caused by compile command:\n" + command_string
            )
            return False
        except PermissionError:
            command_string = ""
            for word in command_array:
                command_string += word + " "
            messagebox.showerror(
                "Error in HDL-SCHEM-Editor", "PermissionError caused by compile command:\n" + command_string
            )
            return False
        if flipflop_stat and flipflop_stat_list:
            # When several commands are concatenated in "compile through hierarchy command",
            # then flipflop_stat_list is filled only by 1 command.
            self._write_simulator_messages_into_file("flipflop", flipflop_stat_list)
            flipflop_dict = self._create_flipflop_dict_from_simulator_messages(flipflop_stat_list)
            sum_of_flipflops = self._calculate_sum_of_flipflops(flipflop_dict)
            table_for_log = self._create_table_for_log_tab(flipflop_dict, sum_of_flipflops)
            self._put_flipflop_table_into_messages_tab(table_for_log)
        if toggle_stat and toggle_stat_list:
            # When several commands are concatenated in "compile through hierarchy command",
            # then toggle_stat_list is filled only by 1 command.
            self._write_simulator_messages_into_file("toggle", toggle_stat_list)
            toggle_dict = self._create_toggle_dict_from_simulator_messages(toggle_stat_list)
            toggle_table = self._create_toggle_table(toggle_dict)
            # Create a table for toggle statistics for the log tab.
            # Zeilenanfang löschen
            # Instance-name holen
            # Signal-Namen holen
            # Wenn "reached" enthalten, dann Zustandsnamen holen
            # Anzahl holen
            # Weil die Reihenfolge der Meldunge unklar ist, alles in einen Dictionary einfügen:
            # Schlüssel: (Instance-Name, Signal-Name, Zustandsname)
            # Wert: Anzahl
            self._put_toggle_table_into_messages_tab(toggle_table)
        return True

    def _replace_variables(self, command_array):
        module_name = self.design.get_module_name()
        generate_path_value = self.design.get_generate_path_value()
        file_name1 = generate_path_value + "/" + module_name + "_e.vhd"
        file_name2 = (
            generate_path_value
            + "/"
            + module_name
            + "_"
            + self.window.notebook_top.diagram_tab.architecture_name
            + ".vhd"
        )
        file_name3 = generate_path_value + "/" + module_name + ".vhd"
        if self.design.get_language() == "Verilog":
            file_name4 = generate_path_value + "/" + module_name + ".v"
        elif self.design.get_language() == "SystemVerilog":
            file_name4 = generate_path_value + "/" + module_name + ".sv"
        else:
            file_name4 = ""
        for index, _ in enumerate(command_array):
            command_array[index] = re.sub(r"\$file1", file_name1, command_array[index])
            command_array[index] = re.sub(r"\$file2", file_name2, command_array[index])
            command_array[index] = re.sub(r"\$file3", file_name3, command_array[index])
            command_array[index] = re.sub(r"\$file", file_name4, command_array[index])
            command_array[index] = re.sub(r"\$name", module_name, command_array[index])
            command_array[index] = re.sub(
                r"\$hdl-file-list", "hdl_file_list_" + module_name + ".txt", command_array[index]
            )

    def _write_simulator_messages_into_file(self, kind, stat_list):
        # The file is written into the current working directory, which is the directory set in the Control-tab or
        # the directory where HSE was started.
        with open(f"{kind}_statistic_simulator_messages.txt", "w", encoding="utf-8") as fileobject:
            for stat_list_line in stat_list:
                fileobject.write(stat_list_line)

    def _create_flipflop_dict_from_simulator_messages(self, flipflop_stat_list):
        flipflop_dict = {}
        for flipflop_stat_list_line in flipflop_stat_list:
            # The instance name has the HDL-simulator naming style. When GHDL is used,
            # this means the name looks like ":top-module:sub-module:".
            if "no clocked signals found" in flipflop_stat_list_line:
                instance_name = re.sub(
                    r".*flipflop_statistics for instance (.*) no clocked signals found.*",
                    r"\1",
                    flipflop_stat_list_line,
                    flags=re.DOTALL,
                )
                signal_name = "no-clocked-signal-existent"
            else:
                instance_name = re.sub(
                    r".*flipflop_statistics for instance (.*) signal .*",
                    r"\1",
                    flipflop_stat_list_line,
                    flags=re.DOTALL,
                )
                signal_name = re.sub(r".* signal (.*?) .*", r"\1", flipflop_stat_list_line, flags=re.DOTALL)
                signal_name = re.sub(r"\(.*", "", signal_name)  # Remove sub-indices from signal name.
            generate_condition = ""
            flipflops = ""
            factor = ""
            if "element-length" in flipflop_stat_list_line:
                factor = int(re.sub(r".*=", "", flipflop_stat_list_line))
            if "generate-condition" in flipflop_stat_list_line:
                generate_condition = re.sub(r".*==", "", flipflop_stat_list_line).strip()
            if " uses " in flipflop_stat_list_line:
                flipflops = re.sub(r".* uses (.*) flipflop.*", r"\1", flipflop_stat_list_line, flags=re.DOTALL).strip()
            if " unknown " in flipflop_stat_list_line:
                flipflops = "?"
            if instance_name not in flipflop_dict:
                flipflop_dict[instance_name] = {}
            if signal_name not in flipflop_dict[instance_name]:
                flipflop_dict[instance_name][signal_name] = {}
            if generate_condition != "":
                flipflop_dict[instance_name][signal_name]["generate_condition"] = generate_condition
            if flipflops != "":
                flipflop_dict[instance_name][signal_name]["flipflops"] = flipflops
            if factor != "":
                if "factor" not in flipflop_dict[instance_name][signal_name]:
                    flipflop_dict[instance_name][signal_name]["factor"] = factor
                else:
                    flipflop_dict[instance_name][signal_name]["factor"] *= factor
        self._fix_flipflop_numbers_by_generates(flipflop_dict)
        self._fix_flipflop_numbers_by_factors(flipflop_dict)
        return flipflop_dict

    def _fix_flipflop_numbers_by_generates(self, flipflop_dict):
        for _, signal_name_dict in flipflop_dict.items():
            for _, signal_prop_dict in signal_name_dict.items():
                if "generate_condition" in signal_prop_dict and (
                    signal_prop_dict["generate_condition"] == "false"  # VHDL simulator
                    or signal_prop_dict["generate_condition"] == "0"
                ):  # Verilog simulator
                    signal_prop_dict["flipflops"] = "0"

    def _fix_flipflop_numbers_by_factors(self, flipflop_dict):
        for _, signal_name_dict in flipflop_dict.items():
            for _, signal_prop_dict in signal_name_dict.items():
                if "factor" in signal_prop_dict:
                    signal_prop_dict["flipflops"] = str(
                        int(signal_prop_dict["flipflops"]) * int(signal_prop_dict["factor"])
                    )

    def _calculate_sum_of_flipflops(self, flipflop_dict):
        sum_of_flipflops = 0  # Sum of flipflops in complete design
        for _, signal_name_dict in flipflop_dict.items():
            if "no-clocked-signal-existent" not in signal_name_dict:
                for _, signal_prop_dict in signal_name_dict.items():
                    if signal_prop_dict["flipflops"] != "" and signal_prop_dict["flipflops"] != "?":
                        sum_of_flipflops += int(signal_prop_dict["flipflops"])
        return sum_of_flipflops

    def _create_table_for_log_tab(self, flipflop_dict, sum_of_flipflops):
        instance_names = sorted(list(flipflop_dict.keys()))
        table = []
        # The characters '§', '#', '%' will later all be replaced by the character '|' in self._indent_equal().
        # Using these characters instead makes it easy to align them:
        table.append("    | Instance-Name § Signal-Name # Flipflops %")
        if self.design.get_language() == "VHDL":
            separator_character = ":"
            index_of_instance_name = -2
        else:
            separator_character = "."
            index_of_instance_name = -1
        if instance_names:
            indent_init = instance_names[0].count(separator_character)
            for instance_name in instance_names:
                indent_new = instance_name.count(separator_character)
                if separator_character in instance_name:
                    instance_name_short = instance_name.split(separator_character)[index_of_instance_name]
                else:  # This is for simulators which use a different character as separator.
                    instance_name_short = instance_name
                for signal_name in flipflop_dict[instance_name]:
                    if signal_name != "no-clocked-signal-existent":
                        table.append(
                            "    | "
                            + " " * 4 * (indent_new - indent_init)
                            + instance_name_short
                            + " § "
                            + signal_name
                            + " # "
                            + flipflop_dict[instance_name][signal_name]["flipflops"]
                            + " %"
                        )
                    else:
                        table.append(
                            "    | "
                            + " " * 4 * (indent_new - indent_init)
                            + instance_name_short
                            + " § "
                            + " # "
                            + "          %"
                        )
        index_separator1 = self._indent_equal(table, "§", shift_right=False)
        index_separator2 = self._indent_equal(table, "#", shift_right=False)
        index_separator3 = self._indent_equal(table, "%", shift_right=True)
        table_for_log = "\n"
        table_for_log += "    " + "-" * (index_separator3 + 1 - 4) + "\n"
        table_for_log += table[0] + "\n"
        table_for_log += (
            "    "
            + "-" * (index_separator1 - 4)
            + "+"
            + "-" * (index_separator2 - index_separator1 - 1)
            + "+"
            + "-" * (index_separator3 - index_separator2)
            + "\n"
        )
        for line_index, line in enumerate(table):
            if line_index != 0:
                table_for_log += line + "\n"
        table_for_log += "    " + "-" * (index_separator3 + 1 - 4) + "\n"
        table_for_log += (
            " " * (index_separator2 - 19)
            + "Total flipflop sum:  "
            + " " * (index_separator3 - index_separator2 - len(str(sum_of_flipflops)) - 3)
            + str(sum_of_flipflops)
            + "\n"
        )
        return table_for_log

    def _indent_equal(self, table, separator_character, shift_right=False):
        max_index = 0
        for line in table:
            index_of_separator = line.find(separator_character)
            if index_of_separator > max_index:
                max_index = index_of_separator
        for line_index, line in enumerate(table):
            index_of_separator = line.find(separator_character)
            delta = max_index - index_of_separator
            table[line_index] = re.sub(separator_character, " " * delta + "|", line)
            if shift_right:
                table[line_index] = re.sub(r"\|(\s*)([0-9.]+)(\s*)", r"|\3\2\1", table[line_index])
        return max_index

    def _put_flipflop_table_into_messages_tab(self, table_for_log):
        self.log_tab.insert_line_in_log(table_for_log, state_after_insert="disabled")
        current_working_directory = self.design.get_working_directory()
        current_module_name = self.design.get_module_name()
        if "/" in current_working_directory:
            current_working_directory += "/"
            current_module_name += "/"
        else:
            current_working_directory += "\\"
            current_module_name += "\\"
        self.log_tab.insert_line_in_log(
            "File with all simulator messages regarding flipflop statistic:\n"
            + current_working_directory
            + current_module_name
            + "flipflop_statistic_simulator_messages.txt\n\n",
            state_after_insert="disabled",
        )

    def _create_toggle_dict_from_simulator_messages(self, toggle_stat_list):
        toggle_dict = {}
        for line in toggle_stat_list:
            line_short = line.split("toggle_statistics for instance")[1]
            word_list = line_short.split()
            instance_name = word_list[0]
            signal_name = word_list[1].split("(")[0]  # remove all indices
            if word_list[3] == "reached":
                state_name = word_list[4]
                count = word_list[5]
            else:
                state_name = ""
                count = word_list[4]
            if instance_name not in toggle_dict:
                toggle_dict[instance_name] = {}
            if signal_name not in toggle_dict[instance_name]:
                toggle_dict[instance_name][signal_name] = {}
                toggle_dict[instance_name][signal_name]["count"] = []
                toggle_dict[instance_name][signal_name]["state_name"] = []
            toggle_dict[instance_name][signal_name]["count"].append(int(count))
            toggle_dict[instance_name][signal_name]["state_name"].append(state_name)
        return toggle_dict

    def _create_toggle_table(self, toggle_dict):
        instance_names = sorted(list(toggle_dict.keys()))
        table = []
        # The characters '§', '#', '%' will later all be replaced by the character '|' in self._indent_equal().
        # Using these characters instead makes it easy to align them:
        table.append("    | Instance-Name § Signal-Name # Count % State &")
        if self.design.get_language() == "VHDL":
            separator_character = ":"
            index_of_instance_name = -2
        else:
            separator_character = "."
            index_of_instance_name = -1
        if instance_names:
            indent_init = instance_names[0].count(separator_character)
            for instance_name in instance_names:
                indent_new = instance_name.count(separator_character)
                if separator_character in instance_name:
                    instance_name_short = instance_name.split(separator_character)[index_of_instance_name]
                else:  # This is for simulators which use a different character as separator.
                    instance_name_short = instance_name
                signal_names = sorted(list(toggle_dict[instance_name].keys()))
                for signal_name in signal_names:
                    count_list = toggle_dict[instance_name][signal_name]["count"]
                    state_list = toggle_dict[instance_name][signal_name]["state_name"]
                    if state_list[0] == "":
                        count = (
                            str(min(count_list)) + "..." + str(max(count_list))
                            if len(count_list) > 1
                            else str(count_list[0])
                        )
                        table.append(
                            "    | "
                            + " " * 4 * (indent_new - indent_init)
                            + instance_name_short
                            + " § "
                            + signal_name
                            + " # "
                            + count
                            + " % "
                            + ""
                            + " &"
                        )
                    else:
                        for index, state in enumerate(state_list):
                            table.append(
                                "    | "
                                + " " * 4 * (indent_new - indent_init)
                                + instance_name_short
                                + " § "
                                + signal_name
                                + " # "
                                + str(count_list[index])
                                + " % "
                                + state
                                + " &"
                            )
        index_separator1 = self._indent_equal(table, "§", shift_right=False)
        index_separator2 = self._indent_equal(table, "#", shift_right=False)
        index_separator3 = self._indent_equal(table, "%", shift_right=True)
        index_separator4 = self._indent_equal(table, "&", shift_right=False)
        table_for_log = "\n"
        table_for_log += "    " + "-" * (index_separator4 + 1 - 4) + "\n"  # Border before headline
        table_for_log += table[0] + "\n"  # Headline
        table_for_log += (  # Border after headline
            "    "
            + "-" * (index_separator1 - 4)
            + "+"
            + "-" * (index_separator2 - index_separator1 - 1)
            + "+"
            + "-" * (index_separator3 - index_separator2 - 1)
            + "+"
            + "-" * (index_separator4 - index_separator3)
            + "\n"
        )
        for line_index, line in enumerate(table):
            if line_index != 0:
                table_for_log += line + "\n"  # Table content
        table_for_log += "    " + "-" * (index_separator4 + 1 - 4) + "\n"  # Border after table

        return table_for_log

    def _put_toggle_table_into_messages_tab(self, toggle_table):
        self.log_tab.insert_line_in_log(toggle_table, state_after_insert="disabled")
        current_working_directory = self.design.get_working_directory()
        current_module_name = self.design.get_module_name()
        if "/" in current_working_directory:
            current_working_directory += "/"
            current_module_name += "/"
        else:
            current_working_directory += "\\"
            current_module_name += "\\"
        self.log_tab.insert_line_in_log(
            "File with all simulator messages regarding toggle statistic:\n"
            + current_working_directory
            + current_module_name
            + "toggle_statistic_simulator_messages.txt\n\n",
            state_after_insert="disabled",
        )
