"""This notebook tab shows the generated VHDL code."""

import os
import re
import tkinter as tk
from tkinter import messagebox, ttk

import constants
from codegen import hdl_generate_functions
from gui import line_number_dialog, link_dictionary
from hdl_parser import vhdl_parsing
from widgets import color_changer, custom_text


class NotebookHdlTab:
    """This class describes the notebook tab which shows the generated HDL code."""

    def __init__(self, root, window, notebook):
        self.root = root
        self.window = window
        self.line_number_under_pointer = -1
        self.last_line_number_of_file1 = 0
        self.size_of_file1_line_number = 0
        self.size_of_file2_line_number = 0

        self.hdl_frame = ttk.Frame(notebook, style="My.TFrame")
        self.hdl_frame.grid()
        self.hdl_frame.rowconfigure(0, weight=0)  # Row for button-frame
        self.hdl_frame.rowconfigure(1, weight=1)  # Row for text
        self.hdl_frame.columnconfigure(0, weight=1)  # Column for text
        self.hdl_frame.columnconfigure(1, weight=0)  # Column for scrollbar
        # Widgets in hdl_frame:
        self.hdl_frame_button_frame = ttk.Frame(self.hdl_frame, style="My.TFrame")
        self.hdl_frame_text = custom_text.CustomText(
            self.hdl_frame,
            text_name="generated_hdl",
            undo=False,
            font=(self.root.style_admin_ref.font_name, 10),
            wrap=tk.WORD,
            window=self.window,
            parser=vhdl_parsing.VhdlParser,
            region={"vhdl": "entity_context", "verilog": "module"},
            store_in_design_data=False,
            disabled=True,
            has_line_numbers=True,
        )
        self.hdl_frame_text.configure(highlightthickness=0)  # hide focus border
        self.hdl_frame_text_scroll = ttk.Scrollbar(
            self.hdl_frame,
            orient=tk.VERTICAL,
            cursor="arrow",
            command=self.hdl_frame_text.yview,
            style="My.Vertical.TScrollbar",
        )
        self.hdl_frame_text.config(yscrollcommand=self.hdl_frame_text_scroll.set)
        # Positions of widgets in hdl_frame:
        self.hdl_frame_button_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E))
        self.hdl_frame_text.grid(row=1, column=0, sticky=(tk.N, tk.W, tk.E, tk.S))
        self.hdl_frame_text_scroll.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.S, tk.N))

        # Widgets in button_frame:
        link_help_label = ttk.Label(
            self.hdl_frame_button_frame,
            text='Follow links by left mouse button: Without "Alt" to source, '
            'with "Alt" to source in external editor (if the line is part of a Block).',
            padding=5,
            style="My.TLabel",
        )
        # Positions of widgets in button_frame:
        link_help_label.grid(row=0, column=0, sticky=tk.E)
        self.hdl_frame_button_frame.columnconfigure(0, weight=1)

        notebook.add(self.hdl_frame, sticky=tk.N + tk.E + tk.W + tk.S, text="generated HDL")

        # Add bindings:
        self.hdl_frame_text.bind("<Motion>", self._cursor_move)
        self.hdl_frame_text.bind("<Button-3>", self._show_menu)
        self.hdl_frame_text.bind("<Alt-g>", self._jump_to_line)

    def _cursor_move(self, _):
        if self.hdl_frame_text.get("1.0", tk.END + "- 1 char") == "":
            return
        # Determine current cursor position:
        delta_x = self.hdl_frame_text.winfo_pointerx() - self.hdl_frame_text.winfo_rootx()
        delta_y = self.hdl_frame_text.winfo_pointery() - self.hdl_frame_text.winfo_rooty()
        index_string = self.hdl_frame_text.index(f"@{delta_x},{delta_y}")
        # Determine current line number:
        line_number = int(re.sub(r"\..*", "", index_string))
        # Check if cursor is on a different line than before:
        if line_number != self.line_number_under_pointer:
            self.hdl_frame_text.tag_delete("underline")
            file_name, file_name_architecture = self.window.design.get_file_names()
            if line_number > self.last_line_number_of_file1:
                line_number_in_file = line_number - self.last_line_number_of_file1
                selected_file = file_name_architecture
                start_index_of_underline = self.size_of_file2_line_number  # size includes ':'
            else:
                line_number_in_file = line_number
                selected_file = file_name
                start_index_of_underline = self.size_of_file1_line_number  # size includes ':'
            while self.hdl_frame_text.get(f"{line_number}.{start_index_of_underline}") == " ":
                start_index_of_underline += 1  # move over blanks
            if (
                # Check for empty architecture or module content:
                selected_file in link_dictionary.LinkDictionary.link_dict_reference.link_dict
                and line_number_in_file
                in link_dictionary.LinkDictionary.link_dict_reference.link_dict[selected_file]["lines"]
            ):
                self.hdl_frame_text.tag_add(  # add tag for all characters until end of line
                    "underline", f"{line_number}.{start_index_of_underline}", f"{line_number}.end"
                )
                self.hdl_frame_text.tag_config("underline", underline=1)
                self.hdl_frame_text.tag_bind(
                    "underline",
                    "<Button-1>",
                    lambda event: link_dictionary.LinkDictionary.link_dict_reference.jump_to_source(
                        selected_file, line_number_in_file
                    ),
                )
                self.hdl_frame_text.tag_bind(
                    "underline",
                    "<Alt-Button-1>",
                    lambda event: link_dictionary.LinkDictionary.link_dict_reference.jump_to_source(
                        selected_file, line_number_in_file, use_external_editor=True
                    ),
                )
            self.line_number_under_pointer = line_number

    def _show_menu(self, event):
        if self.window.menu_bar.prefs_menu.entrycget(0, "label") == "Dark Mode":
            background = "gray92"
            forgeround = "black"
            activebackground = "royal blue"
        else:
            background = "black"
            forgeround = "white"
            activebackground = "gray"
        if self.window.design.get_language() == "VHDL" and self.window.design.get_number_of_files() == 2:
            menu = tk.Menu(
                self.window,
                tearoff=0,
                background=background,
                foreground=forgeround,
                activebackground=activebackground,
            )
            menu.add_command(label="Change entity background color", command=lambda: self._change_color(1))
            menu.add_command(label="Change architecture background color", command=lambda: self._change_color(2))
            menu.add_command(label="Back to default colors", command=self._back_to_default_color)
            menu.add_command(label="Jump to line (Alt-g)", command=self._jump_to_line)
        else:
            menu = tk.Menu(
                self.window,
                tearoff=0,
                background=background,
                foreground=forgeround,
                activebackground=activebackground,
            )
            menu.add_command(label="Change background color", command=lambda: self._change_color(1))
            menu.add_command(label="Back to default color", command=self._back_to_default_color)
        menu.tk_popup(event.x_root, event.y_root)

    def _change_color(self, color_number):
        if self.window.menu_bar.prefs_menu.entrycget(0, "label") == "Dark Mode":
            default_color = constants.PALE_BROWN if color_number == 1 else constants.PALE_YELLOW
        else:
            default_color = "black"
        new_color = color_changer.ColorChanger(default_color, self.window).get_new_color()
        if new_color is not None:
            if color_number == 1:
                for open_window in type(self.window).open_window_dict:
                    open_window.notebook_top.hdl_tab.hdl_frame_text.set_background_color(
                        "generated_entity_bg", new_color
                    )
                self.root.generated_entity_bg = new_color
            elif color_number == 2:
                for open_window in type(self.window).open_window_dict:
                    open_window.notebook_top.hdl_tab.hdl_frame_text.set_background_color("generated_arch_bg", new_color)
                self.root.generated_arch_bg = new_color

    def _back_to_default_color(self):
        for open_window in type(self.window).open_window_dict:
            open_window.notebook_top.hdl_tab.hdl_frame_text.set_default_background_colors()

    def update_hdl_tab_from(self, new_dict):
        """Updates the content of the HDL-tab from the given design dictionary."""
        filename, filename_architecture = self._determine_file_names_from_dict(new_dict)
        # Compare modification time of HDL file against modification_time of design file (.hse):
        path_name = self.window.design.get_path_name()
        if not path_name.startswith(
            "unnamed"
        ) and not hdl_generate_functions.HdlGenerateFunctions.hdl_must_be_generated(
            path_name, filename, filename_architecture, show_message=False
        ):
            # Copy HDL from file into HDL-tab, because HDL-file(s) exists and are "newer" than the design-file.
            try:
                with open(filename, encoding="utf-8") as fileobject:
                    hdl = fileobject.read()
                hdl, self.last_line_number_of_file1 = self._add_line_numbers(hdl)
                self.size_of_file1_line_number = len(str(self.last_line_number_of_file1)) + 1  # "+1" because of ":"
                self.size_of_file2_line_number = 0
                self.hdl_frame_text.insert_text(hdl, state_after_insert="disabled", tags=("generated_entity_bg",))
                for line_number in range(1, self.last_line_number_of_file1 + 1):
                    self.hdl_frame_text.tag_add(
                        "line_number", f"{line_number}.0", f"{line_number}.{self.size_of_file1_line_number}"
                    )
            except FileNotFoundError:
                messagebox.showerror(
                    "Error in HDL-SCHEM-Editor", "File " + filename + " could not be opened for copying into HDL-Tab."
                )
            if new_dict["number_of_files"] == 2:
                # HDL-file exists and was generated after the design-file was saved.
                try:
                    with open(filename_architecture, encoding="utf-8") as fileobject:
                        arch = fileobject.read()
                    arch, last_line_number = self._add_line_numbers(arch)
                    self.size_of_file2_line_number = len(str(last_line_number)) + 1  # "+1" because of string ":"
                    self.hdl_frame_text.insert_text(
                        arch, state_after_insert="disabled", append=True, tags=("generated_arch_bg",)
                    )
                    for line_number in range(1, last_line_number + 1):
                        line_number_with_offset = self.last_line_number_of_file1 + line_number
                        self.hdl_frame_text.tag_add(
                            "line_number",
                            f"{line_number_with_offset}.0",
                            f"{line_number_with_offset}.{self.size_of_file2_line_number}",
                        )
                except FileNotFoundError:
                    messagebox.showwarning(
                        "Error in HDL-SCHEM-Editor",
                        "File "
                        + filename_architecture
                        + " (architecture-file) could not be opened for copying into HDL-Tab.",
                    )
            self.hdl_frame_text.add_syntax_highlight_tags()
            self.hdl_frame_text.add_tab_markup(all_lines=True)
            if self.window.menu_bar.prefs_menu.entrycget(0, "label") == "Dark Mode":
                self.window.menu_bar.configure_tab_markup_in_hdl_tab("Normal Mode")
        else:
            # No HDL was found which could be loaded into HDL-tab, so clear the HDL-tab:
            self.hdl_frame_text.insert_text("", state_after_insert="disabled")

    def _determine_file_names_from_dict(self, new_dict):
        if new_dict["language"] == "VHDL":
            if new_dict["number_of_files"] == 1:
                filename = os.path.join(new_dict["generate_path_value"], new_dict["module_name"] + ".vhd")
                filename_architecture = None
            else:
                filename = os.path.join(new_dict["generate_path_value"], new_dict["module_name"] + "_e.vhd")
                architecture_name = new_dict.get("architecture_name", "struct")
                filename_architecture = os.path.join(
                    new_dict["generate_path_value"], new_dict["module_name"] + "_" + architecture_name + ".vhd"
                )
        else:  # verilog
            filename = os.path.join(new_dict["generate_path_value"], new_dict["module_name"] + ".v")
            filename_architecture = None
        return filename, filename_architecture

    def _add_line_numbers(self, text):
        text_lines = text.split("\n")
        text_length_as_string = str(len(text_lines))
        number_of_needed_digits_as_string = str(len(text_length_as_string))
        content_with_numbers = ""
        for line_number, line in enumerate(text_lines, start=1):
            content_with_numbers += (
                format(line_number, "0" + number_of_needed_digits_as_string + "d") + ": " + line + "\n"
            )
        return content_with_numbers, line_number

    def find_string(self, search_string):
        """Finds the given string in the diagram and highlights it. Called by "Ctrl-f" and by find button."""
        all_text_widgets = [self.hdl_frame_text]
        number_of_matches = 0
        for text_widget in all_text_widgets:
            index = "1.0"
            while index != "":
                index = text_widget.search(search_string, index, nocase=1, stopindex=tk.END)
                if index != "":
                    number_of_matches += 1
                    self.window.notebook_top.show_tab("generated HDL")
                    index2 = index + " + " + str(len(search_string)) + " chars"
                    text_widget.tag_add("selected", index, index2)
                    text_widget.tag_configure("selected", background="blue")
                    text_widget.see(index)
                    continue_search = messagebox.askyesno("Continue ...", "Find next?")
                    text_widget.tag_remove("selected", index, index2)
                    if not continue_search:
                        return -1
                    index = index2
        return number_of_matches

    def _jump_to_line(self, *_) -> None:
        line_number_dialog.LineNumberDialog(self.root, self.window)
