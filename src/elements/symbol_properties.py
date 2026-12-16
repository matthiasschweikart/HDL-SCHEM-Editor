"""
This class opens a window, where the user can modify:
Library name, which can be used for a VHDL-configuration-specification.
Sort of VHDL-configuration-specification: None, embedded configuration, entity-specification
File-name(s) of the source-file(s) of the instance.
Additional directories, where files are located which belong to the instance.
"""

import re
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.filedialog import askopenfilename


class SymbolProperties:
    """This class is used for modifying the properties of a symbol instance."""

    def __init__(self, symbol, root, window):
        self.property_window = tk.Toplevel()
        self.property_window.lift()
        self.property_window.title("Instance properties window")
        self.symbol = symbol
        self.window = window

        # Layout of property window:
        if self.symbol.symbol_definition["language"] == "VHDL":
            instance_name = self.symbol.symbol_definition["instance_name"]["name"]
            instance_name = re.sub(r"\s*--.*", "", instance_name)
            configuration_label = ttk.Label(
                self.property_window,
                text="VHDL Configuration for " + instance_name + ":",
                padding=5,
                style="MyUnderlined.TLabel",
            )
        else:
            configuration_label = ttk.Label(
                self.property_window,
                text="Symbolic library name into which "
                + self.symbol.symbol_definition["entity_name"]["name"]
                + " will be compiled (information for hdl-file-list only):",
                padding=5,
                style="My.TLabel",
            )
        configuration_frame = ttk.Frame(self.property_window, style="My.TFrame")
        source_label = ttk.Label(
            self.property_window,
            text="Source of " + self.symbol.symbol_definition["entity_name"]["name"] + ":",
            padding=5,
            style="MyUnderlined.TLabel",
        )
        source_frame = ttk.Frame(self.property_window, style="My.TFrame")
        appearance_label = ttk.Label(self.property_window, text="Appearance:", padding=5, style="MyUnderlined.TLabel")
        appearance_frame = ttk.Frame(self.property_window, style="My.TFrame")
        generation_label = ttk.Label(self.property_window, text="Generation:", padding=5, style="MyUnderlined.TLabel")
        generation_frame = ttk.Frame(self.property_window, style="My.TFrame")
        button_frame = ttk.Frame(self.property_window, style="My.TFrame")

        configuration_label.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.S, tk.N))
        configuration_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.S, tk.N))
        source_label.grid(row=2, column=0, sticky=(tk.W, tk.E))
        source_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.S, tk.N))
        appearance_label.grid(row=4, column=0, sticky=(tk.W, tk.E))
        appearance_frame.grid(row=5, column=0, sticky=(tk.W, tk.E, tk.S, tk.N))
        generation_label.grid(row=6, column=0, sticky=(tk.W, tk.E))
        generation_frame.grid(row=7, column=0, sticky=(tk.W, tk.E, tk.S, tk.N))
        button_frame.grid(row=8, column=0, sticky=(tk.W, tk.E))
        self.property_window.rowconfigure(3, weight=1)
        self.property_window.columnconfigure(0, weight=1)

        # Layout of configuration_frame:
        if self.symbol.symbol_definition["language"] == "VHDL":
            self.old_library_name = self.symbol.symbol_definition["configuration"]["library"]
            self.library_name = tk.StringVar()
            self.library_name.set(self.old_library_name)
            config_lib_label = ttk.Label(
                configuration_frame, text="VHDL Library Name for instance:", padding=5, style="My.TLabel"
            )
            config_lib_entry = ttk.Entry(
                configuration_frame, width=23, textvariable=self.library_name, style="My.TEntry"
            )
            config_statement = ttk.Label(
                configuration_frame, text="Configuration Statement:", padding=5, style="My.TLabel"
            )
            self.old_configuration = self.symbol.symbol_definition["configuration"]["config_statement"]
            self.config_var = tk.StringVar()  # Must be a attribute (self.), only then set() works.
            self.config_var.set(self.old_configuration)
            config_button1 = ttk.Radiobutton(
                configuration_frame,
                takefocus=False,
                variable=self.config_var,
                value="None",
                padding=5,
                text="None",
                style="My.TRadiobutton",
            )
            config_button2 = ttk.Radiobutton(
                configuration_frame,
                takefocus=False,
                variable=self.config_var,
                value="Embedded",
                padding=5,
                text="Embedded",
                style="My.TRadiobutton",
            )
            config_button3 = ttk.Radiobutton(
                configuration_frame,
                takefocus=False,
                variable=self.config_var,
                value="At Instance",
                padding=5,
                text="At Instance",
                style="My.TRadiobutton",
            )
            self.old_architecture = self.symbol.symbol_definition["architecture_name"]
            self.arch_var = tk.StringVar()  # Must be an attribute (self.), only then set() works.
            self.arch_var.set(self.old_architecture)
            config_arch_label = ttk.Label(
                configuration_frame, text="VHDL Architecture Name for instance:", padding=5, style="My.TLabel"
            )
            if "architecture_list" in self.symbol.symbol_definition:
                combobox_list = self.symbol.symbol_definition["architecture_list"]
            else:
                combobox_list = []  # Old designs do not have an "architecture_list"
            config_arch_entry = ttk.Combobox(
                configuration_frame, textvariable=self.arch_var, values=combobox_list, style="My.TCombobox"
            )
            config_arch_entry.selection_clear()
            config_arch_entry.bind("<<ComboboxSelected>>", lambda event: config_arch_entry.selection_clear())
            config_arch_empty1 = ttk.Label(configuration_frame, text="", padding=5, style="My.TLabel")
            config_arch_empty2 = ttk.Label(configuration_frame, text="", padding=5, style="My.TLabel")
            config_arch_empty3 = ttk.Label(configuration_frame, text="", padding=5, style="My.TLabel")
            config_arch_empty4 = ttk.Label(configuration_frame, text="", padding=5, style="My.TLabel")
            configuration_frame.columnconfigure(5, weight=1)
            config_lib_label.grid(row=0, column=0, sticky=(tk.W, tk.E))
            config_lib_entry.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.S, tk.N))
            config_statement.grid(row=0, column=2, sticky=(tk.W, tk.E))
            config_button1.grid(row=0, column=3, sticky=(tk.W, tk.E))
            config_button2.grid(row=0, column=4, sticky=(tk.W, tk.E))
            config_button3.grid(row=0, column=5, sticky=(tk.W, tk.E))
            config_arch_label.grid(row=1, column=0, sticky=(tk.W, tk.E))
            config_arch_entry.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.S, tk.N))
            config_arch_empty1.grid(row=1, column=2, sticky=(tk.W, tk.E, tk.S, tk.N))
            config_arch_empty2.grid(row=1, column=3, sticky=(tk.W, tk.E))
            config_arch_empty3.grid(row=1, column=4, sticky=(tk.W, tk.E))
            config_arch_empty4.grid(row=1, column=5, sticky=(tk.W, tk.E))
        else:
            self.old_library_name = self.symbol.symbol_definition["configuration"]["library"]
            self.library_name = tk.StringVar()
            self.library_name.set(self.old_library_name)
            config_lib_label = ttk.Label(
                configuration_frame, text="Verilog Library Name:", padding=5, style="My.TLabel"
            )
            config_lib_entry = ttk.Entry(
                configuration_frame, width=23, textvariable=self.library_name, style="My.TEntry"
            )
            config_statement = ttk.Label(configuration_frame, text="", padding=5, style="My.TLabel")
            self.old_configuration = self.symbol.symbol_definition["configuration"]["config_statement"]
            self.config_var = tk.StringVar()  # Must be a attribute (self.), only then set() works.
            self.config_var.set(self.old_configuration)
            self.old_architecture = self.symbol.symbol_definition["architecture_name"]  # Not used for verilog
            self.arch_var = tk.StringVar()  # Not used for verilog.
            configuration_frame.columnconfigure(2, weight=1)
            config_lib_label.grid(row=0, column=0, sticky=(tk.W, tk.E))
            config_lib_entry.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.S, tk.N))
            config_statement.grid(row=0, column=2, sticky=(tk.W, tk.E))

        # Layout of source_frame:
        self.old_file_name = self.symbol.symbol_definition["filename"]
        self.old_architecture_file_name = self.symbol.symbol_definition["architecture_filename"]
        if self.old_architecture_file_name not in ("", self.old_file_name):  # Only true for VHDL instances
            self.old_source_file_values = self.old_file_name + ", " + self.old_architecture_file_name
        else:
            self.old_source_file_values = self.old_file_name
        if self.old_file_name.endswith(".hse") or self.old_file_name.endswith(".hfe"):
            state_of_additional_sources = tk.DISABLED
        else:
            state_of_additional_sources = tk.NORMAL
        self.source_file_values = tk.StringVar()
        self.source_file_values.set(self.old_source_file_values)
        self.old_additional_files = self.symbol.symbol_definition["additional_files"]  # List of file-names
        old_additional_files_string = ""
        for old_additional_file in self.old_additional_files:
            old_additional_files_string += old_additional_file + "\n"
        source_file_label = ttk.Label(source_frame, text="Source File-Names:", padding=5, style="My.TLabel")
        source_file_entry = ttk.Entry(source_frame, textvariable=self.source_file_values, width=80, style="My.TEntry")
        source_file_button = ttk.Button(source_frame, text="Add ...", command=self._set_path, style="My.TButton")
        source_add_label = ttk.Label(
            source_frame,
            text="Additional Sources\n(editable only\nfor HDL designs):",
            padding=5,
            state=state_of_additional_sources,
            style="My.TLabel",
        )
        source_additional_frame = ttk.Frame(source_frame)
        source_add_button = ttk.Button(
            source_frame, text="Add ...", command=self._add_path, state=state_of_additional_sources, style="My.TButton"
        )
        source_file_label.grid(row=0, column=0, sticky=(tk.W, tk.E))
        source_file_entry.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.S, tk.N))
        source_file_button.grid(row=0, column=2, sticky=tk.W)
        source_add_label.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N))
        source_additional_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.S, tk.N))
        source_add_button.grid(row=1, column=2, sticky=(tk.W, tk.E, tk.N))
        source_frame.rowconfigure(1, weight=1)
        source_frame.columnconfigure(1, weight=1)

        mode = self.window.menu_bar.prefs_menu.entrycget(0, "label")
        if mode == "Dark Mode":
            fg_color = "black"
            bg_color = "white"
            # self.property_window.option_add("*TCombobox*Listbox.background", "white")
            # self.property_window.option_add("*TCombobox*Listbox.foreground", "black")
            # self.property_window.option_add("*TCombobox*Listbox.selectBackground", "#0078D7")
            # self.property_window.option_add("*TCombobox*Listbox.selectForeground", "white")
            # self.property_window.option_add("*TCombobox*Listbox.highlightThickness", "1")
        else:
            fg_color = "white"
            bg_color = "black"
            # self.property_window.option_add("*TCombobox*Listbox.background", "black")
            # self.property_window.option_add("*TCombobox*Listbox.foreground", "white")
            # self.property_window.option_add("*TCombobox*Listbox.selectBackground", "black")
            # self.property_window.option_add("*TCombobox*Listbox.selectForeground", "white")
            # self.property_window.option_add("*TCombobox*Listbox.highlightThickness", "1")
        # Layout of source_additional_frame:
        # "font": ("TkDefaultFont", 9, "underline"),
        self.source_additional_text = tk.Text(
            source_additional_frame,
            fg=fg_color,
            bg=bg_color,
            # font=(root.style_admin_ref.font_name, 10),
            font=("TkDefaultFont", 9),
            height=3,
            undo=True,
            maxundo=-1,
            state=tk.NORMAL,
        )
        self.source_additional_text.insert("1.0", old_additional_files_string)
        self.source_additional_text.configure(state=state_of_additional_sources)
        source_scroll_bar = ttk.Scrollbar(
            source_additional_frame,
            orient=tk.VERTICAL,
            cursor="arrow",
            command=self.source_additional_text.yview,
            style="My.Vertical.TScrollbar",
        )
        self.source_additional_text.config(yscrollcommand=source_scroll_bar.set)
        self.source_additional_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.S, tk.N))
        source_scroll_bar.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.S, tk.N))
        source_additional_frame.rowconfigure(0, weight=1)
        source_additional_frame.columnconfigure(0, weight=1)
        source_additional_frame.columnconfigure(1, weight=0)

        # Layout of appearance_frame:
        appearance_range_label = ttk.Label(
            appearance_frame, text="Port range visibility:", padding=5, style="My.TLabel"
        )
        self.old_port_range_visibility = self.symbol.symbol_definition["port_range_visibility"]
        self.appearance_var = tk.StringVar()
        self.appearance_var.set(self.old_port_range_visibility)
        appearance_button1 = ttk.Radiobutton(
            appearance_frame,
            takefocus=False,
            variable=self.appearance_var,
            value="Show",
            padding=5,
            text="Show",
            style="My.TRadiobutton",
        )
        appearance_button2 = ttk.Radiobutton(
            appearance_frame,
            takefocus=False,
            variable=self.appearance_var,
            value="Hide",
            padding=5,
            text="Hide",
            style="My.TRadiobutton",
        )
        appearance_frame.columnconfigure(2, weight=1)
        appearance_range_label.grid(row=0, column=0, sticky=(tk.W, tk.E))
        appearance_button1.grid(row=0, column=1, sticky=(tk.W, tk.E))
        appearance_button2.grid(row=0, column=2, sticky=(tk.W, tk.E))

        # Layout of generation_frame
        generation_path_label = ttk.Label(
            generation_frame, text="HDL generation path:", width=21, padding=5, style="My.TLabel"
        )
        self.generation_path_var = tk.StringVar()
        self.generation_path_var.set(self.symbol.symbol_definition["generate_path_value"])
        generation_path_entry = ttk.Entry(
            generation_frame, textvariable=self.generation_path_var, state=tk.DISABLED, style="My.TEntry"
        )
        generation_dummy_label = ttk.Label(generation_frame, padding=5, width=10, style="My.TLabel")
        generation_number_files_label = ttk.Label(
            generation_frame, text="HDL number of files:", padding=5, style="My.TLabel"
        )
        generation_number_files = ttk.Label(
            generation_frame, text=self.symbol.symbol_definition["number_of_files"], padding=5, style="My.TLabel"
        )
        generation_frame.columnconfigure(1, weight=1)
        generation_path_label.grid(row=0, column=0, sticky=(tk.W, tk.E))
        generation_path_entry.grid(row=0, column=1, sticky=(tk.W, tk.E))
        generation_dummy_label.grid(row=0, column=2, sticky=(tk.W, tk.E))
        generation_number_files_label.grid(row=1, column=0, sticky=(tk.W, tk.E))
        generation_number_files.grid(row=1, column=1, sticky=(tk.W, tk.E))

        # Layout of button row:
        button_save = ttk.Button(button_frame, text="Store", command=self._save, padding=5, style="My.TButton")
        button_cancel = ttk.Button(
            button_frame, text="Cancel", command=self._close_window, padding=5, style="My.TButton"
        )
        button_free = ttk.Label(button_frame, text="", style="My.TLabel")
        button_frame.columnconfigure(2, weight=1)
        button_save.grid(row=0, column=0, sticky=tk.W)
        button_cancel.grid(row=0, column=1, sticky=tk.W)
        button_free.grid(row=0, column=2, sticky=(tk.W, tk.E, tk.S, tk.N))

    def _set_path(self):
        path = askopenfilename()
        if path != "":
            old_entry = self.source_file_values.get()
            if old_entry == "":
                self.source_file_values.set(path)
            else:
                self.source_file_values.set(old_entry + ", " + path)

    def _add_path(self):
        path = askopenfilename()
        if path != "":
            self.source_additional_text.insert(tk.END, path + "\n")

    def _save(self):
        new_configuration = self.config_var.get()
        new_library_name = self.library_name.get()
        new_architecture = self.arch_var.get()
        new_file_names = self.source_file_values.get().replace("\\", "/")
        new_file_names_list = new_file_names.split(",")
        new_file_names_list = [entry.strip() for entry in new_file_names_list]
        new_file_name = new_file_names_list[0]
        new_architecture_file_name = new_file_names_list[1] if len(new_file_names_list) > 1 else new_file_names_list[0]
        instance_language = self._get_language(new_file_name)
        if instance_language == "unknown":
            messagebox.showerror(
                "Error in HDL-SCHEM-Editor",
                "The file "
                + new_file_name
                + " must be a VHDL-, Verilog-, Systemverilog-, HDL-SCHEM-Editor-, HDL-FSM-Editor- File",
            )
            return
        new_additional_source_files_string = self.source_additional_text.get("1.0", tk.END + "- 1 chars").strip()
        new_additional_source_files_string = new_additional_source_files_string.replace("\\", "/")
        if new_additional_source_files_string == "":
            new_additional_source_file_list = []
        else:
            new_additional_source_file_list = new_additional_source_files_string.split("\n")
            new_additional_source_file_list = [entry.strip() for entry in new_additional_source_file_list]
            new_additional_source_file_list = [
                entry for entry in new_additional_source_file_list if entry
            ]  # remove empty lines
        new_port_range_visibility = self.appearance_var.get()
        update_list = {}
        if new_library_name != self.old_library_name:
            update_list["library"] = new_library_name
        if new_architecture != self.old_architecture:
            update_list["architecture_name"] = new_architecture
        if new_configuration != self.old_configuration:
            update_list["config_statement"] = new_configuration
        if new_file_name != self.old_file_name:
            update_list["filename"] = new_file_name
        if new_architecture_file_name != self.old_architecture_file_name:
            update_list["architecture_filename"] = new_architecture_file_name
        if new_additional_source_file_list != self.old_additional_files:
            update_list["additional_files"] = new_additional_source_file_list
        if new_port_range_visibility != self.old_port_range_visibility:
            update_list["port_range_visibility"] = new_port_range_visibility
        self.symbol.update(update_list, store_in_design_and_stack=True)
        self._close_window()

    def _get_language(self, filename):
        if filename.endswith(".vhd"):
            return "VHDL"
        elif filename.endswith(".v"):
            return "Verilog"
        elif filename.endswith(".sv"):
            return "SystemVerilog"
        elif filename.endswith(".hse"):
            return "schematic"
        elif filename.endswith(".hfe"):
            return "fsm"
        else:
            return "unknown"

    def _close_window(self):
        self.property_window.destroy()
