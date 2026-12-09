"""Class for the insertion of a blocks"""

import os
import re
import tkinter as tk
from tkinter import messagebox

import constants
from actions import edit_ext
from elements import block_rectangle
from gui import line_numbers_to_show
from hdl_parser import verilog_parsing, vhdl_parsing
from widgets import color_changer, custom_text


class Block:
    """This class is used for the insertion of a block."""

    def __init__(
        self,
        root,
        window,  # : schematic_window.SchematicWindow,
        diagram_tab,  # : notebook_diagram_tab.NotebookDiagramTab,
        # When called by button "new Block" then the following parameters are empty:
        fill_color=None,
        rect_coords=None,
        text_coords=None,
        text="",
        block_tag=None,
        number_of_lines_to_show=0,
    ):
        self.root = root
        self.window = window
        self.diagram_tab = diagram_tab
        self.text_ref = None
        self.number_of_lines_to_show = number_of_lines_to_show
        self.event_x = 0
        self.event_y = 0
        self.canvas_id = 0
        self.rectangle_canvas_id = 0
        self.rectangle_reference = None
        self.funcid_delete = None
        self.func_id_motion = None
        self.func_id_button = None
        self.func_id_leave = None
        self.func_id_escape = None
        self.func_id_button_release = None
        self.sym_bind_funcid_button = None
        self.sym_bind_funcid_enter1 = None
        self.sym_bind_funcid_leave1 = None
        self.sym_bind_funcid_enter2 = None
        self.sym_bind_funcid_leave2 = None
        self.sym_bind_funcid_men1 = None
        self.sym_bind_funcid_men2 = None
        self.sym_bind_funcid_men3 = None
        label = self.window.menu_bar.prefs_menu.entrycget(0, "label")
        if label == "Dark Mode":
            active_color = constants.BLOCK_ACTIVE_COLOR_NORMAL_MODE
            text_and_outline_color = constants.BLOCK_TEXT_AND_OUTLINE_COLOR_NORMAL_MODE
        else:
            active_color = constants.BLOCK_ACTIVE_COLOR_DARK_MODE
            text_and_outline_color = constants.BLOCK_TEXT_AND_OUTLINE_COLOR_DARK_MODE
        if block_tag is None:
            self.object_tag = "block_" + str(self.window.design.get_block_id())
            self.window.design.inc_block_id()
            self.diagram_tab.remove_canvas_bindings_for_butoon_1_and_3()
            self.window.config(cursor="cross")
            fill_color = (
                constants.BLOCK_FILL_COLOR_NORMAL_MODE if label == "Dark Mode" else constants.BLOCK_FILL_COLOR_DARK_MODE
            )
            self._create_bindings_for_insertion_at_canvas(text_and_outline_color, active_color, fill_color)
        else:
            self.object_tag = block_tag
            # In contrary to the symbols the block's fill color is always stored. Therefore it is not clear, if the
            # user did change the fill color manually or if still the default fill color is used.
            # Because probably a user will not change the block color to the dark mode default color in normal mode or
            # change the block color to the normal mode default color in dark mode, this check can be used to
            # select the correct default color:
            if label == "Dark Mode" and fill_color == constants.BLOCK_FILL_COLOR_DARK_MODE:
                # Design uses the default fill color of "Dark Mode", but is now opened in "Normal Mode":
                fill_color = constants.BLOCK_FILL_COLOR_NORMAL_MODE
            elif label == "Normal Mode" and fill_color == constants.BLOCK_FILL_COLOR_NORMAL_MODE:
                # Design uses the default fill color of "Normal Mode", but is now opened in "Dark Mode":
                fill_color = constants.BLOCK_FILL_COLOR_DARK_MODE
            self._draw_at_location(rect_coords, text_and_outline_color, active_color, fill_color, text_coords, text)

    def configure_mode(self, new_mode):
        """Configure the appearance of the block based on the given mode."""
        self.text_ref.configure_mode(new_mode)
        if new_mode == "Dark Mode":
            self.diagram_tab.canvas.itemconfigure(
                self.rectangle_canvas_id,
                fill=constants.BLOCK_FILL_COLOR_DARK_MODE,  # rectangle fill color
                outline=constants.BLOCK_TEXT_AND_OUTLINE_COLOR_DARK_MODE,
                activeoutline=constants.BLOCK_ACTIVE_COLOR_DARK_MODE,  # outline color, when cursor is over rect.
            )
        else:
            self.diagram_tab.canvas.itemconfigure(
                self.rectangle_canvas_id,
                fill=constants.BLOCK_FILL_COLOR_NORMAL_MODE,
                outline=constants.BLOCK_TEXT_AND_OUTLINE_COLOR_NORMAL_MODE,
                activeoutline=constants.BLOCK_ACTIVE_COLOR_NORMAL_MODE,
            )

    def _draw_once_at_event_location(self, event, text_and_outline_color, active_color, fill_color):
        references_to_connected_wires = []
        self.func_id_motion = self.diagram_tab.canvas.bind(
            "<Motion>", lambda event: self._move_to(event, references_to_connected_wires, "middle")
        )
        self.event_x = self.diagram_tab.canvas.canvasx(event.x)
        self.event_y = self.diagram_tab.canvas.canvasy(event.y)
        # Positions the text at a "beautiful" position inside the rectangle by subtracting half the grid size:
        self.event_x -= (
            self.event_x % self.diagram_tab.design.get_grid_size() - self.diagram_tab.design.get_grid_size() / 2
        )
        self.event_y -= (
            self.event_y % self.diagram_tab.design.get_grid_size() - self.diagram_tab.design.get_grid_size() / 2
        )
        text = "Insert code by mouse-click or by Ctrl+e"
        text = "-- " + text if self.window.design.get_language() == "VHDL" else "// " + text
        rect_coords = None
        self._draw(
            rect_coords,
            [
                self.event_x + self.diagram_tab.design.get_grid_size(),
                self.event_y + self.diagram_tab.design.get_grid_size(),
            ],
            text_and_outline_color,
            active_color,
            fill_color,
            text=text,
        )

    def _draw(self, rect_coords, text_coords, text_and_outline_color, active_color, fill_color, text):
        # print("rect_coords, text_coords:", rect_coords, text_coords, text)
        if self.window.notebook_top.control_tab.language.get() == "VHDL":
            parser = vhdl_parsing.VhdlParser
        else:
            parser = verilog_parsing.VerilogParser
        self.text_ref = custom_text.CustomText(
            self.diagram_tab.canvas,
            window=self.window,
            parser=parser,
            foreground=text_and_outline_color,
            relief="flat",
            borderwidth=0,
            font=(self.root.style_admin_ref.font_name, self.window.design.get_font_size()),
            text_name="block-text",
            region={"vhdl": "architecture_body", "verilog": "declaration_region"},
            store_in_design_data=True,
            undo=True,
            maxundo=-1,
            parent=self,  # CustomText needs a reference to the parent block for calling store_item.
            wrap=tk.WORD,
        )
        self.text_ref.grid()
        self.text_ref.insert("1.0", text)
        self.text_ref.configure(bg=fill_color)
        self._update_size_of_text_ref()  # needed to get a correctly sized canvas window-item in the next step.
        self.canvas_id = self.diagram_tab.canvas.create_window(
            text_coords[0],
            text_coords[1],
            window=self.text_ref,
            anchor="nw",
            tags=("block-text", self.object_tag, "layer3", "schematic-element"),
        )
        if rect_coords is None:  # None when inserting by mouse, not None when inserting by file read.
            rect_coords = self.diagram_tab.canvas.bbox(self.canvas_id)
            rect_coords = self._get_coords_expanded_to_grid(rect_coords)
            # Increase the rectanle, because the text is shifted to the right:
            rect_coords[2] = rect_coords[2] + self.window.design.get_grid_size()
        self.rectangle_reference = block_rectangle.BlockRectangle(
            self.window,
            self.diagram_tab,
            rect_coords,
            text_and_outline_color,
            fill_color,
            active_color,
            self.object_tag,
            push_design_to_stack=False,
        )
        self.rectangle_canvas_id = self.rectangle_reference.get_canvas_id()
        self.diagram_tab.sort_layers()

    def _update_size_of_text_ref(self) -> None:
        nr_of_lines = 0
        nr_of_characters_in_line = 0
        max_line_length = 0
        text = self.text_ref.get("1.0", tk.END + "-1c")
        for c in text:
            if c != "\n":
                nr_of_characters_in_line += 1
                max_line_length = max(nr_of_characters_in_line, max_line_length)
            else:
                nr_of_lines += 1
                nr_of_characters_in_line = 0
        if max_line_length != 0:  # text is not empty
            nr_of_lines += 1
        max_line_length = max(max_line_length, 10)
        self.text_ref.config(width=max_line_length)
        self.text_ref.config(height=nr_of_lines)

    def _get_coords_expanded_to_grid(self, enclosing_rectangle, old_height_before_zoom=0, old_width_before_zoom=0):
        new_enclosing_rectangle = list(enclosing_rectangle)
        remainder_1 = (
            enclosing_rectangle[0] % self.window.design.get_grid_size()
        )  # Remember: the result of the %-operation gets the sign from the divisor!
        if remainder_1 != 0:
            new_enclosing_rectangle[0] -= remainder_1  # increase the rectangle!
        remainder_2 = enclosing_rectangle[2] % self.window.design.get_grid_size()
        if remainder_2 != 0:
            if remainder_1 > remainder_2:  # increase by remainder_1 is bigger than decrease by remainder_2
                new_enclosing_rectangle[2] -= (
                    remainder_2  # decrease the rectangle, but in sum an increase for the rectangle.
                )
            else:
                new_enclosing_rectangle[2] += self.window.design.get_grid_size() - remainder_2  # increase the rectangle
        remainder_1 = enclosing_rectangle[1] % self.window.design.get_grid_size()
        if remainder_1 != 0:
            new_enclosing_rectangle[1] -= remainder_1  # increase!
        remainder_2 = enclosing_rectangle[3] % self.window.design.get_grid_size()
        if remainder_2 != 0:
            if remainder_1 > remainder_2:  # increase by remainder_1 is bigger than decrease by remainder_2
                new_enclosing_rectangle[3] -= remainder_2  # decrease!
            else:
                new_enclosing_rectangle[3] += self.window.design.get_grid_size() - remainder_2  # increase the rectangle
        # Increase to at least 2*grid_size x 2*grid_size:
        if (
            abs(new_enclosing_rectangle[2] - new_enclosing_rectangle[0] - self.window.design.get_grid_size())
            <= self.window.design.get_grid_size() / 10
        ):
            new_enclosing_rectangle[2] += self.window.design.get_grid_size()
        if (
            abs(new_enclosing_rectangle[3] - new_enclosing_rectangle[1] - self.window.design.get_grid_size())
            <= self.window.design.get_grid_size() / 10
        ):
            new_enclosing_rectangle[3] += self.window.design.get_grid_size()
        if old_height_before_zoom != 0:  # Only true, when zoom is involved.
            new_height = (new_enclosing_rectangle[3] - new_enclosing_rectangle[1]) / self.window.design.get_grid_size()
            while int(new_height) < int(old_height_before_zoom):
                new_enclosing_rectangle[3] += self.window.design.get_grid_size()
                new_height = (
                    new_enclosing_rectangle[3] - new_enclosing_rectangle[1]
                ) / self.window.design.get_grid_size()
        if old_width_before_zoom != 0:  # Only true, when zoom is involved.
            new_width = (new_enclosing_rectangle[2] - new_enclosing_rectangle[0]) / self.window.design.get_grid_size()
            while int(new_width) < int(old_width_before_zoom):
                new_enclosing_rectangle[2] += self.window.design.get_grid_size()
                new_width = (
                    new_enclosing_rectangle[2] - new_enclosing_rectangle[0]
                ) / self.window.design.get_grid_size()
        return new_enclosing_rectangle

    def _end_inserting(self):
        references_to_connected_wires = []
        self.move_to_grid(references_to_connected_wires)
        self._add_bindings_to_block()
        self._restore_diagram_tab_canvas_bindings()
        self.store_item(push_design_to_stack=True, signal_design_change=True)

    def move_to_grid(self, references_to_connected_wires, touching_point="middle"):
        """Moves the block to the grid, so that it looks nice and all coordinates are integer values."""
        rectangle_coords = self.diagram_tab.canvas.coords(self.rectangle_canvas_id)
        if touching_point in ["middle", "top_left"]:
            remainder_x = rectangle_coords[0] % self.window.design.get_grid_size()
            remainder_y = rectangle_coords[1] % self.window.design.get_grid_size()
        elif touching_point == "top_right":
            remainder_x = rectangle_coords[2] % self.window.design.get_grid_size()
            remainder_y = rectangle_coords[1] % self.window.design.get_grid_size()
        elif touching_point == "bottom_right":
            remainder_x = rectangle_coords[2] % self.window.design.get_grid_size()
            remainder_y = rectangle_coords[3] % self.window.design.get_grid_size()
        else:  # if touching_point=="bottom_left":
            remainder_x = rectangle_coords[0] % self.window.design.get_grid_size()
            remainder_y = rectangle_coords[3] % self.window.design.get_grid_size()
        delta_x = -remainder_x
        delta_y = -remainder_y
        if remainder_x > self.window.design.get_grid_size() / 2:
            delta_x += self.window.design.get_grid_size()
        if remainder_y > self.window.design.get_grid_size() / 2:
            delta_y += self.window.design.get_grid_size()
        delta_x, delta_y = self._move_item(delta_x, delta_y, touching_point)
        self._move_connected_wires(references_to_connected_wires, touching_point, delta_x, delta_y, "last_time")

    def _reject(self):
        if self.rectangle_reference is not None:
            self._restore_diagram_tab_canvas_bindings()
            self.diagram_tab.canvas.focus_set()  # needed to catch Ctrl-z, which is bound to Canvas.
            self.diagram_tab.canvas.delete(self.canvas_id)
            self.rectangle_reference.delete_item(push_design_to_stack=False)
            del (
                self
            )  # Once the last reference to an object is deleted, the object will be removed by garbage collection.

    def _restore_diagram_tab_canvas_bindings(self):
        self.window.config(cursor="arrow")
        self._remove_insertion_bindings_from_canvas()
        self.diagram_tab.create_canvas_bindings_for_button_1_and_3()

    def _move_start(self, event):
        self.event_x = self.diagram_tab.canvas.canvasx(event.x)
        self.event_y = self.diagram_tab.canvas.canvasy(event.y)
        block_coords = self.diagram_tab.canvas.coords(self.rectangle_canvas_id)
        touching_point = self._get_touching_point(block_coords)
        block_coords_ext = []  # Extend the coordinates, after zoom sometimes overlapping is not guaranteed anymore.
        block_coords_ext.append(block_coords[0] - 1)
        block_coords_ext.append(block_coords[1] - 1)
        block_coords_ext.append(block_coords[2] + 1)
        block_coords_ext.append(block_coords[3] + 1)
        list_overlapping = self.diagram_tab.canvas.find_overlapping(*block_coords_ext)
        references_to_connected_wires = self._get_references_to_connected_wires(block_coords, list_overlapping)
        self.func_id_motion = self.diagram_tab.canvas.tag_bind(
            self.rectangle_canvas_id,
            "<Motion>",
            lambda event: self._move_to(event, references_to_connected_wires, touching_point),
        )
        self.func_id_button_release = self.diagram_tab.canvas.tag_bind(
            self.rectangle_canvas_id,
            "<ButtonRelease-1>",
            lambda event: self._move_end(references_to_connected_wires, touching_point),
        )

    def _get_touching_point(self, rectangle_coords):
        distance = 10
        if self.event_x < rectangle_coords[0] + distance and self.event_y < rectangle_coords[1] + distance:
            return "top_left"
        if self.event_x > rectangle_coords[2] - distance and self.event_y < rectangle_coords[1] + distance:
            return "top_right"
        if self.event_x < rectangle_coords[0] + distance and self.event_y > rectangle_coords[3] - distance:
            return "bottom_left"
        if self.event_x > rectangle_coords[2] - distance and self.event_y > rectangle_coords[3] - distance:
            return "bottom_right"
        return "middle"

    def _get_references_to_connected_wires(self, block_coords, list_overlapping):
        references_to_connected_wires = []
        for canvas_id in list_overlapping:
            if self.diagram_tab.canvas.type(canvas_id) == "line" and "grid_line" not in self.diagram_tab.canvas.gettags(
                canvas_id
            ):
                line_coords = self.diagram_tab.canvas.coords(canvas_id)
                # A wire is "connected" if a wire-end-point touches the block and
                # the wire hits the block with a right angle in this point.
                if (
                    self._coords_are_equal(line_coords[0], block_coords[0])  # left of block
                    and block_coords[1] <= line_coords[1] <= block_coords[3]
                ):  #        and # inside block
                    references_to_connected_wires.append(
                        (self.diagram_tab.design.get_references([canvas_id])[0], "first", "left")
                    )
                elif (
                    self._coords_are_equal(line_coords[0], block_coords[2])  # right of block
                    and block_coords[1] <= line_coords[1] <= block_coords[3]
                ):  #        and # inside block
                    references_to_connected_wires.append(
                        (self.diagram_tab.design.get_references([canvas_id])[0], "first", "right")
                    )
                elif (
                    self._coords_are_equal(line_coords[1], block_coords[1])  # top of block
                    and block_coords[0] <= line_coords[0] <= block_coords[2]
                ):  #       and # inside block
                    references_to_connected_wires.append(
                        (self.diagram_tab.design.get_references([canvas_id])[0], "first", "top")
                    )
                elif (
                    self._coords_are_equal(line_coords[1], block_coords[3])  # bottom of block
                    and block_coords[0] <= line_coords[0] <= block_coords[2]
                ):  #       and # inside block
                    references_to_connected_wires.append(
                        (self.diagram_tab.design.get_references([canvas_id])[0], "first", "bottom")
                    )
                elif (
                    self._coords_are_equal(line_coords[-2], block_coords[0])
                    and block_coords[1] <= line_coords[-1] <= block_coords[3]
                ):  #  and
                    references_to_connected_wires.append(
                        (self.diagram_tab.design.get_references([canvas_id])[0], "last", "left")
                    )
                elif (
                    self._coords_are_equal(line_coords[-2], block_coords[2])
                    and block_coords[1] <= line_coords[-1] <= block_coords[3]
                ):  #  and
                    references_to_connected_wires.append(
                        (self.diagram_tab.design.get_references([canvas_id])[0], "last", "right")
                    )
                elif (
                    self._coords_are_equal(line_coords[-1], block_coords[1])
                    and block_coords[0] <= line_coords[-2] <= block_coords[2]
                ):  #  and
                    references_to_connected_wires.append(
                        (self.diagram_tab.design.get_references([canvas_id])[0], "last", "top")
                    )
                elif (
                    self._coords_are_equal(line_coords[-1], block_coords[3])
                    and block_coords[0] <= line_coords[-2] <= block_coords[2]
                ):  #  and
                    references_to_connected_wires.append(
                        (self.diagram_tab.design.get_references([canvas_id])[0], "last", "bottom")
                    )
                else:
                    pass  # no wire is connected to the block", line_coords, block_coords)
        return references_to_connected_wires

    def _coords_are_equal(self, coord1, coord2):
        return abs(coord1 - coord2) < 0.25 * self.window.design.get_grid_size()

    def _move_to(self, event, references_to_connected_wires, touching_point):
        new_event_x = self.diagram_tab.canvas.canvasx(event.x)
        new_event_y = self.diagram_tab.canvas.canvasy(event.y)
        delta_x = new_event_x - self.event_x
        delta_y = new_event_y - self.event_y
        delta_x, delta_y = self._move_item(delta_x, delta_y, touching_point)
        self._move_connected_wires(references_to_connected_wires, touching_point, delta_x, delta_y, "not move end")
        self.event_x = new_event_x
        self.event_y = new_event_y

    def _move_connected_wires(self, references_to_connected_wires, touching_point, delta_x, delta_y, move_phase):
        for reference in references_to_connected_wires:
            reference_to_wire = reference[0]
            moved_point = reference[1]  # first or last point of wire
            connected_to = reference[2]  # top, right, bottom, left side of block
            if touching_point == "middle":
                reference_to_wire.move_wire_end_point(move_phase, moved_point, delta_x, delta_y)
            else:
                if touching_point == "top_left":
                    if connected_to == "left":
                        reference_to_wire.move_wire_end_point(move_phase, moved_point, delta_x, 0)
                    elif connected_to == "top":
                        reference_to_wire.move_wire_end_point(move_phase, moved_point, 0, delta_y)
                elif touching_point == "top_right":
                    if connected_to == "right":
                        reference_to_wire.move_wire_end_point(move_phase, moved_point, delta_x, 0)
                    elif connected_to == "top":
                        reference_to_wire.move_wire_end_point(move_phase, moved_point, 0, delta_y)
                elif touching_point == "bottom_right":
                    if connected_to == "right":
                        reference_to_wire.move_wire_end_point(move_phase, moved_point, delta_x, 0)
                    elif connected_to == "bottom":
                        reference_to_wire.move_wire_end_point(move_phase, moved_point, 0, delta_y)
                elif touching_point == "bottom_left":
                    if connected_to == "left":
                        reference_to_wire.move_wire_end_point(move_phase, moved_point, delta_x, 0)
                    elif connected_to == "bottom":
                        reference_to_wire.move_wire_end_point(move_phase, moved_point, 0, delta_y)

    def _move_end(self, references_to_connected_wires, touching_point):
        self.diagram_tab.canvas.tag_unbind(self.rectangle_canvas_id, "<Motion>", self.func_id_motion)
        self.diagram_tab.canvas.tag_unbind(self.rectangle_canvas_id, "<ButtonRelease-1>", self.func_id_button_release)
        self.move_to_grid(references_to_connected_wires, touching_point)
        self.store_item(push_design_to_stack=True, signal_design_change=True)

    def _move_item(self, delta_x, delta_y, touching_point):
        if touching_point == "middle":
            self.rectangle_reference.move_item(delta_x, delta_y)
            self.diagram_tab.canvas.move(self.canvas_id, delta_x, delta_y)
        else:
            corner_was_moved = self.rectangle_reference.move_corner(delta_x, delta_y, touching_point)
            if corner_was_moved:
                if touching_point == "top_left":
                    self.diagram_tab.canvas.move(self.canvas_id, delta_x, delta_y)
                elif touching_point == "top_right":
                    self.diagram_tab.canvas.move(self.canvas_id, 0, delta_y)
                elif touching_point == "bottom_left":
                    self.diagram_tab.canvas.move(self.canvas_id, delta_x, 0)
                else:  # touching_point=="bottom_right"
                    pass  # As the ancher point of the text is top left, nothing has to be done here.
            else:
                return 0, 0
        return delta_x, delta_y

    def select_item(self):
        """Removes the bindings from the block, so that the block gets selected when clicking on it."""
        self._remove_bindings_from_block()

    def unselect_item(self):
        """Adds the bindings back to the block, so that the block behaves normally when not selected."""
        self._add_bindings_to_block()

    def _draw_at_location(self, rect_coords, text_and_outline_color, active_color, fill_color, text_coords, text):
        self._draw(rect_coords, text_coords, text_and_outline_color, active_color, fill_color, text)
        self._add_bindings_to_block()
        self.store_item(push_design_to_stack=False, signal_design_change=False)
        # Because at store_item with signal_design_change=False the syntax highlight tags are not added automatically,
        # we add them manually here:
        self.text_ref.add_syntax_highlight_tags()
        self.text_ref.add_tab_markup(all_lines=True)

    def _add_bindings_to_block(self):
        self.sym_bind_funcid_button = self.diagram_tab.canvas.tag_bind(
            self.rectangle_canvas_id, "<Button-1>", self._move_start
        )
        self.sym_bind_funcid_enter1 = self.diagram_tab.canvas.tag_bind(
            self.rectangle_canvas_id, "<Enter>", lambda event: self._at_enter()
        )
        self.sym_bind_funcid_leave1 = self.diagram_tab.canvas.tag_bind(
            self.rectangle_canvas_id, "<Leave>", lambda event: self._at_leave()
        )
        self.sym_bind_funcid_men1 = self.diagram_tab.canvas.tag_bind(
            self.rectangle_canvas_id, "<ButtonRelease-3>", self._show_menu
        )
        self.sym_bind_funcid_enter2 = self.diagram_tab.canvas.tag_bind(
            self.canvas_id, "<Enter>", lambda event: self._at_enter()
        )
        self.sym_bind_funcid_leave2 = self.diagram_tab.canvas.tag_bind(
            self.canvas_id, "<Leave>", lambda event: self._at_leave()
        )
        self.sym_bind_funcid_men2 = self.diagram_tab.canvas.tag_bind(
            self.canvas_id, "<ButtonRelease-3>", self._show_menu
        )
        self.sym_bind_funcid_men3 = self.text_ref.bind("<ButtonRelease-3>", self._show_menu)
        self.text_ref.bind("<MouseWheel>", self.diagram_tab._scroll_wheel)  # MouseWheel used at Windows.
        self.text_ref.bind("<Button-4>", self.diagram_tab._scroll_wheel)  # MouseWheel-Scroll-Up used at Linux.
        self.text_ref.bind("<Button-5>", self.diagram_tab._scroll_wheel)  # MouseWheel-Scroll-Down used at Linux.
        self.text_ref.bind("<Control-MouseWheel>", self.diagram_tab.zoom_wheel)  # MouseWheel Windows.
        self.text_ref.bind("<Control-Button-4>", self.diagram_tab.zoom_wheel)  # MouseWheel-Scroll-Up Linux
        self.text_ref.bind("<Control-Button-5>", self.diagram_tab.zoom_wheel)  # MouseWheel-Scroll-Down Lin
        self.text_ref.bind("<Control-e>", lambda event: self._edit_in_external_editor(self.diagram_tab.design))
        self.text_ref.bind("<Control-E>", lambda event: self._create_capslock_warning("E"))

    def _remove_bindings_from_block(self):
        if self.sym_bind_funcid_button is not None:
            self.diagram_tab.canvas.tag_unbind(self.rectangle_canvas_id, "<Button-1>", self.sym_bind_funcid_button)
            self.diagram_tab.canvas.tag_unbind(self.rectangle_canvas_id, "<Enter>", self.sym_bind_funcid_enter1)
            self.diagram_tab.canvas.tag_unbind(self.rectangle_canvas_id, "<Leave>", self.sym_bind_funcid_leave1)
            self.diagram_tab.canvas.tag_unbind(self.rectangle_canvas_id, "<ButtonRelease-3>", self.sym_bind_funcid_men1)
            self.diagram_tab.canvas.tag_unbind(self.canvas_id, "<Enter>", self.sym_bind_funcid_enter2)
            self.diagram_tab.canvas.tag_unbind(self.canvas_id, "<Leave>", self.sym_bind_funcid_leave2)
            self.diagram_tab.canvas.tag_unbind(self.canvas_id, "<ButtonRelease-3>", self.sym_bind_funcid_men2)
            self.text_ref.unbind("<ButtonRelease-3>", self.sym_bind_funcid_men3)
            self.sym_bind_funcid_button = None
            self.sym_bind_funcid_enter1 = None
            self.sym_bind_funcid_leave1 = None
            self.sym_bind_funcid_enter2 = None
            self.sym_bind_funcid_leave2 = None
            self.sym_bind_funcid_men1 = None
            self.sym_bind_funcid_men2 = None
            self.sym_bind_funcid_men3 = None

    def _create_bindings_for_insertion_at_canvas(self, text_and_outline_color, active_color, fill_color):
        self.func_id_motion = self.diagram_tab.canvas.bind(
            "<Motion>",
            lambda event, text_and_outline_color=text_and_outline_color: self._draw_once_at_event_location(
                event, text_and_outline_color, active_color, fill_color
            ),
        )
        self.func_id_button = self.diagram_tab.canvas.bind("<Button-1>", lambda event: self._end_inserting())
        self.func_id_leave = self.diagram_tab.canvas.bind("<Leave>", lambda event: self._reject())
        self.func_id_escape = self.window.bind("<Escape>", lambda event: self._reject())

    def _remove_insertion_bindings_from_canvas(self):
        self.diagram_tab.canvas.unbind("<Motion>", self.func_id_motion)
        self.diagram_tab.canvas.unbind("<Button-1>", self.func_id_button)
        self.diagram_tab.canvas.unbind("<Leave>", self.func_id_leave)
        self.window.unbind("<Escape>", self.func_id_escape)
        self.func_id_motion = None
        self.func_id_button = None
        self.func_id_leave = None
        self.func_id_escape = None

    def _show_menu(self, event):
        if self.window.menu_bar.prefs_menu.entrycget(0, "label") == "Dark Mode":
            background = "gray92"
            forgeround = "black"
            activebackground = "royal blue"
        else:
            background = "black"
            forgeround = "white"
            activebackground = "gray"
        menu1 = tk.Menu(
            self.window, tearoff=0, background=background, foreground=forgeround, activebackground=activebackground
        )
        menu1.add_command(label="Change color", command=self._change_color)
        menu1.add_command(label="Change number of lines to show", command=self._change_number_of_lines_to_show)
        menu1.tk_popup(event.x_root, event.y_root)
        return "break"

    def _change_color(self):
        default_color = (
            constants.BLOCK_FILL_COLOR_NORMAL_MODE
            if self.window.menu_bar.prefs_menu.entrycget(0, "label") == "Dark Mode"
            else constants.BLOCK_FILL_COLOR_DARK_MODE
        )
        new_color = color_changer.ColorChanger(default_color, self.window).get_new_color()
        if new_color is not None:
            self.diagram_tab.canvas.itemconfig(self.rectangle_canvas_id, fill=new_color)
            self.text_ref.config(bg=new_color)
            self.store_item(push_design_to_stack=True, signal_design_change=True)

    def _change_number_of_lines_to_show(self):
        ref = line_numbers_to_show.LineNumberToShowDialog(self.window, self.number_of_lines_to_show)
        self.number_of_lines_to_show = ref.get_number()
        if self.text_ref.cget("state") == tk.DISABLED:
            self.text_ref.configure(state=tk.NORMAL)
            self._restore_text_from_design()
        # store_item() will also resize the block if number_of_lines_to_show is different from 0:
        self.store_item(push_design_to_stack=True, signal_design_change=True)

    def _restore_text_from_design(self):
        complete_text = self.window.design.get_text_of_block(self.canvas_id)
        self.text_ref.delete("1.0", tk.END)
        self.text_ref.insert("1.0", complete_text)
        self.text_ref.edit_reset()  # Reset the undo/redo stack after restoring the text

    def _close_menu(self, menue_window, menu):
        menu.destroy()
        self.diagram_tab.canvas.delete(menue_window)

    def _at_enter(self):
        if not self.diagram_tab.canvas.find_withtag("selected"):
            self.diagram_tab.canvas.focus_set()  # Needed for the next line.
            self.diagram_tab.canvas.focus(self.canvas_id)  # Needed for Control-e to edit the text under the mouse.
            self.funcid_delete = self.diagram_tab.canvas.bind(
                "<Delete>", lambda event: self._delete_text_and_rectangle()
            )

    def _at_leave(self):
        self._restore_delete_binding()

    def _create_capslock_warning(self, character):
        messagebox.showwarning(
            "HDl_SCHEM-Editor",
            "There is no shortcut for the capital letter '" + character + "'.\n" + "Perhaps CapsLock is activated.",
        )

    def _restore_delete_binding(self):
        if (
            self.funcid_delete is not None
        ):  # Check is needed, because sometimes a select-rectangle and the delete-binding both perform a delete.
            self.diagram_tab.canvas.unbind("<Delete>", self.funcid_delete)
            self.funcid_delete = None
            self.diagram_tab.canvas.bind("<Delete>", lambda event: self.diagram_tab._delete_selection())

    def _delete_text_and_rectangle(self):
        self.rectangle_reference.delete_item(push_design_to_stack=False)
        self.delete_item(push_design_to_stack=True)

    def delete_item(self, push_design_to_stack):
        """Deletes the block"""
        self._restore_delete_binding()
        self.diagram_tab.canvas.delete(self.canvas_id)
        self.window.design.remove_canvas_item_from_dictionary(self.canvas_id, push_design_to_stack)
        # The next is needed because when "self" is deleted after entering the symbol, no _at_leave will take place:
        self.diagram_tab.create_canvas_bindings_for_button_1_and_3()
        del self  # Once the last reference to an object is deleted, the object will be removed by garbage collection.

    def store_item(self, push_design_to_stack, signal_design_change):
        """Stores the block"""
        if self.text_ref.cget("state") == tk.DISABLED:  # text is shortened.
            self.text_ref.configure(state=tk.NORMAL)
            self._restore_text_from_design()  # Works without adding syntax highlighting (important at long text).
        self._update_size_of_text_ref()  # _restore_text_from_design or a user edit action changed the size of the text.
        self._store_block_in_canvas_dictionary(push_design_to_stack, signal_design_change)
        if self.number_of_lines_to_show != 0:
            self._shorten_text()  # Works without adding syntax highlighting.
            self._update_size_of_text_ref()
            self.text_ref.configure(state=tk.DISABLED)
        if signal_design_change or self.text_ref.cget("state") == tk.DISABLED:
            self.text_ref.add_syntax_highlight_tags()
            self.text_ref.add_tab_markup(all_lines=True)

    def _store_block_in_canvas_dictionary(self, push_design_to_stack, signal_design_change):
        rectangle_coords = self.diagram_tab.canvas.coords(self.rectangle_canvas_id)
        fill_color = self.diagram_tab.canvas.itemcget(self.rectangle_canvas_id, "fill")
        text_coords = self.diagram_tab.canvas.coords(self.canvas_id)
        text = self.text_ref.get("1.0", "end-1c")
        self.window.design.store_block_in_canvas_dictionary(
            self.canvas_id,
            self,
            rectangle_coords,
            fill_color,
            text_coords,
            text,
            self.object_tag,
            self.number_of_lines_to_show,
            push_design_to_stack,
            signal_design_change,
        )

    def _shorten_text(self) -> None:
        start_index_hidden_part = self.text_ref.index("1.0" + f"+{self.number_of_lines_to_show} lines")
        self.text_ref.delete(start_index_hidden_part, tk.END + "- 1 chars")
        comment_string = "--" if self.diagram_tab.design.get_language() == "VHDL" else "//"
        self.text_ref.insert(
            start_index_hidden_part,
            "\n" + comment_string + " Use Ctrl-e to edit or set number of lines to show to 0.\n",
        )

    def remove_blanks_at_line_ends(self, text):
        """Removes blanks at the end of lines, which were added to make the text selectable at any place."""
        text_wo_blanks = re.sub("[ ]*$", "", text, flags=re.MULTILINE)
        return text_wo_blanks

    # def get_ids(self):
    #     return [self.canvas_id, self.rectangle_canvas_id]

    def get_object_tag(self):
        """Returns the object tag of the block, which is needed for moving."""
        return self.object_tag

    def add_pasted_tag_to_all_canvas_items(self):
        """Adds the 'pasted_tag' to all canvas items of the block."""
        self.diagram_tab.canvas.addtag_withtag("pasted_tag", self.canvas_id)

    def adapt_coordinates_by_factor(self, factor):
        """Adapts the coordinates of the block by a factor, which is needed for zooming."""
        coords = self.diagram_tab.canvas.coords(self.canvas_id)
        coords = [value * factor for value in coords]
        self.diagram_tab.canvas.coords(self.canvas_id, coords)

    def _edit_in_external_editor(self, design):
        file_name_tmp = "hdl-schem-editor.tmp.vhd" if design.get_language() == "VHDL" else "hdl-schem-editor.tmp.v"
        complete_text = self.window.design.get_text_of_block(self.canvas_id)
        with open(file_name_tmp, "w", encoding="utf-8") as fileobject:
            fileobject.write(complete_text)
        edit_ext.EditExt(design, file_name_tmp, number_of_line=1)
        with open(file_name_tmp, encoding="utf-8") as fileobject:
            new_text = fileobject.read()
        new_text = re.sub("\t", "    ", new_text)
        os.remove(file_name_tmp)
        self.text_ref.configure(state=tk.NORMAL)
        self.text_ref.delete("1.0", "end")
        self.text_ref.insert("1.0", new_text)
        self.text_ref.configure(state=tk.NORMAL)
        self.store_item(push_design_to_stack=True, signal_design_change=True)

    @classmethod
    def get_priority_from_text(cls, text):
        """Extracts the priority from the text, if present."""
        text = re.sub(r"--", "-- ", text)  # make sure that a VHDL-comment can be separated by split at blanks.
        text = re.sub(r"//", "// ", text)  # make sure that a Verilog-comment can be separated by split at blanks.
        word_list = text.split()
        if (word_list[0] == "--" or word_list[0] == "//") and word_list[1].isnumeric():
            return int(word_list[1])
        return -1

    @classmethod
    def fill_all_lines_with_blanks_to_equal_length(cls, text):
        """Fills all lines with blanks to equal length, so that the text can be selected with the mouse at any place"""
        lines = text.splitlines()
        max_line_length = 0
        for line in lines:
            if len(line) > max_line_length:
                max_line_length = len(line)
        new_text = ""
        for line in lines:
            line += " " * (max_line_length - len(line)) + "\n"
            new_text += line
        if text.endswith("\n"):
            return new_text
        return new_text[:-1]
