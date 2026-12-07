"""Reusable tk widgets drawn to match the tavern theme."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..config import C
from .theme import darken, f, lighten, rounded_rect


def bg_of(widget) -> str:
    try:
        return widget.cget("bg")
    except (tk.TclError, AttributeError):
        return C["bg"]


class RButton(tk.Canvas):
    """Rounded, hover-aware button."""

    def __init__(
        self,
        master,
        text: str = "",
        command=None,
        width: int = 200,
        height: int = 46,
        bg: str | None = None,
        fg: str = "#ffffff",
        hover: str | None = None,
        radius: int = 14,
        size: int = 12,
        bold: bool = True,
        outline: str = "",
        parent_bg: str | None = None,
    ):
        self._parent_bg = parent_bg or bg_of(master)
        super().__init__(
            master,
            width=width,
            height=height,
            bg=self._parent_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._text = text
        self._command = command
        self._fill = bg or C["accent"]
        self._hover = hover or lighten(self._fill, 0.14)
        self._fg = fg
        self._radius = radius
        self._size = size
        self._bold = bold
        self._outline = outline
        self._enabled = True
        self._hovering = False
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Configure>", lambda e: self._redraw())
        self._redraw()

    # ------------------------------------------------------------------
    def _redraw(self):
        self.delete("all")
        w = max(2, self.winfo_width() if self.winfo_width() > 1 else int(self["width"]))
        h = max(2, self.winfo_height() if self.winfo_height() > 1 else int(self["height"]))
        fill = self._fill if self._enabled else C["line"]
        if self._enabled and self._hovering:
            fill = self._hover
        text_color = self._fg if self._enabled else C["dim"]
        rounded_rect(
            self,
            1,
            1,
            w - 1,
            h - 1,
            r=self._radius,
            fill=fill,
            outline=self._outline or fill,
            width=1,
        )
        self.create_text(
            w / 2,
            h / 2 - 1,
            text=self._text,
            fill=text_color,
            font=f(self._size, self._bold),
        )

    def set_text(self, text: str):
        self._text = text
        self._redraw()

    def set_enabled(self, value: bool, fill: str | None = None):
        self._enabled = bool(value)
        if fill:
            self._fill = fill
            self._hover = lighten(fill, 0.14)
        self.configure(cursor="hand2" if self._enabled else "arrow")
        self._redraw()

    def set_fill(self, fill: str):
        self._fill = fill
        self._hover = lighten(fill, 0.14)
        self._redraw()

    def _on_enter(self, _e):
        self._hovering = True
        self._redraw()

    def _on_leave(self, _e):
        self._hovering = False
        self._redraw()

    def _on_press(self, _e):
        if self._enabled:
            self._redraw()

    def _on_release(self, e):
        if not self._enabled:
            return
        if 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            if self._command:
                self._command()


class Card(tk.Frame):
    """Flat panel with a border, used for every content block."""

    def __init__(self, master, bg: str | None = None, border: str | None = None, pad: int = 0, **kw):
        bg = bg or C["card"]
        super().__init__(master, bg=bg, highlightbackground=border or C["line"], highlightthickness=1, bd=0, **kw)
        self.body_bg = bg
        self._pad = pad


class IconBadge(tk.Canvas):
    """Small rounded square with a single glyph, used as a section icon."""

    def __init__(self, master, glyph: str = "•", color: str | None = None, size: int = 44,
                 bg: str | None = None, parent_bg: str | None = None):
        self._parent_bg = parent_bg or bg_of(master)
        super().__init__(master, width=size, height=size, bg=self._parent_bg, highlightthickness=0, bd=0)
        self._glyph = glyph
        self._color = color or C["accent"]
        self._size = size
        self.bind("<Configure>", lambda e: self._redraw())
        self._redraw()

    def _redraw(self):
        self.delete("all")
        s = max(8, self.winfo_width() if self.winfo_width() > 1 else self._size)
        rounded_rect(self, 0, 0, s, s, r=int(s * 0.32), fill=darken(self._color, 0.55), outline="")
        self.create_text(s / 2, s / 2 + 1, text=self._glyph, fill=self._color, font=f(int(s * 0.42), True))


class NavCard(Card):
    """A whole card that behaves as one button: icon, title, subtitle, chevron.

    Every child widget is bound, so clicking anywhere on the card navigates —
    not just the chevron.  Hovering tints the whole card.
    """

    def __init__(
        self,
        master,
        title: str,
        subtitle: str = "",
        glyph: str = "›",
        color: str | None = None,
        command=None,
        title_size: int = 14,
        **kw,
    ):
        super().__init__(master, bg=C["card"], **kw)
        self._command = command
        self._color = color or C["accent"]
        outer = tk.Frame(self, bg=C["card"])
        outer.pack(fill="x", padx=18, pady=16)
        self._badge = IconBadge(outer, glyph, self._color, size=44, parent_bg=C["card"])
        self._badge.pack(side="left")
        box = tk.Frame(outer, bg=C["card"])
        box.pack(side="left", padx=16, fill="x", expand=True)
        self._title = tk.Label(box, text=title, bg=C["card"], fg=C["text"], font=f(title_size, True), anchor="w")
        self._title.pack(anchor="w")
        self._sub = tk.Label(box, text=subtitle, bg=C["card"], fg=C["muted"], font=f(10), anchor="w", justify="left")
        if subtitle:
            self._sub.pack(anchor="w", pady=(2, 0))
        self._chevron = tk.Label(outer, text="›", bg=C["card"], fg=C["dim"], font=f(20, True))
        self._chevron.pack(side="right", padx=(8, 2))
        self._tint = []
        self._wire(self)

    # ------------------------------------------------------------------
    def _wire(self, widget):
        widget.configure(cursor="hand2")
        widget.bind("<Button-1>", self._click)
        widget.bind("<Enter>", self._light)
        widget.bind("<Leave>", self._dark)
        self._tint.append(widget)
        for child in widget.winfo_children():
            if isinstance(child, IconBadge):
                child.configure(cursor="hand2")
                child.bind("<Button-1>", self._click)
                child.bind("<Enter>", self._light)
                child.bind("<Leave>", self._dark)
                continue
            self._wire(child)

    def _click(self, _e=None):
        if self._command:
            self._command()
        return "break"

    def _light(self, _e=None):
        self.configure(bg=C["card2"])
        for w in self._tint:
            try:
                w.configure(bg=C["card2"])
            except tk.TclError:
                pass

    def _dark(self, _e=None):
        self.configure(bg=C["card"])
        for w in self._tint:
            try:
                w.configure(bg=C["card"])
            except tk.TclError:
                pass


class Chip(tk.Canvas):
    def __init__(self, master, text="", width=90, height=30, bg=None, fg=None, parent_bg=None, size=10):
        self._parent_bg = parent_bg or bg_of(master)
        super().__init__(master, width=width, height=height, bg=self._parent_bg, highlightthickness=0, bd=0)
        self._text = text
        self._fill = bg or C["card2"]
        self._fg = fg or C["text"]
        self._size = size
        self.bind("<Configure>", lambda e: self._redraw())
        self._redraw()

    def _redraw(self):
        self.delete("all")
        w = self.winfo_width() if self.winfo_width() > 1 else int(self["width"])
        h = self.winfo_height() if self.winfo_height() > 1 else int(self["height"])
        rounded_rect(self, 0, 0, w, h, r=h / 2, fill=self._fill, outline="")
        self.create_text(w / 2, h / 2, text=self._text, fill=self._fg, font=f(self._size, True))

    def set(self, text: str, bg: str | None = None, fg: str | None = None):
        self._text = text
        if bg:
            self._fill = bg
        if fg:
            self._fg = fg
        self._redraw()


class ScrollFrame(tk.Frame):
    """Vertical scroller with a thin themed thumb that hides itself when the
    content already fits.  Mouse wheel routing is handled globally by the app."""

    def __init__(self, master, bg: str | None = None, **kw):
        bg = bg or C["bg"]
        super().__init__(master, bg=bg, **kw)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, yscrollincrement=16)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.thumb = tk.Frame(self, bg=C["line"], width=5)
        self._drag_y = 0
        self._drag_top = 0.0
        self.thumb.bind("<Button-1>", self._drag_start)
        self.thumb.bind("<B1-Motion>", self._drag_move)
        self.canvas.bind("<Button-1>", self._jump)
        self.inner.bind("<Configure>", self._on_inner)
        self.canvas.bind("<Configure>", self._on_canvas)

    # ------------------------------------------------------------------
    def _on_inner(self, _e=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self._update_thumb()

    def _on_canvas(self, e):
        self.canvas.itemconfigure(self._win, width=e.width)
        self._update_thumb()

    def _metrics(self):
        total = max(1, self.inner.winfo_height())
        view = max(1, self.canvas.winfo_height())
        return total, view

    def _update_thumb(self):
        try:
            total, view = self._metrics()
            if total <= view + 2:
                self.thumb.place_forget()
                return
            frac = view / total
            top = self.canvas.yview()[0]
            h = max(28, int(view * frac))
            y = int(top * (view - h))
            self.thumb.place(relx=1.0, x=-7, y=y, width=5, height=h)
        except tk.TclError:
            pass

    def scroll(self, delta: int):
        total, view = self._metrics()
        if total <= view + 2:
            return
        steps = int(-delta / 120) * 3 if delta else 0
        if steps == 0:
            steps = -3 if delta > 0 else 3
        self.canvas.yview_scroll(steps, "units")
        self._update_thumb()

    def scroll_to_end(self):
        self.update_idletasks()
        self.canvas.yview_moveto(1.0)
        self._update_thumb()

    def _drag_start(self, e):
        self._drag_y = e.y_root
        self._drag_top = self.canvas.yview()[0]

    def _drag_move(self, e):
        total, view = self._metrics()
        if total <= view + 2:
            return
        h = max(28, int(view * view / total))
        span = max(1, view - h)
        dy = e.y_root - self._drag_y
        self.canvas.yview_moveto(max(0.0, min(1.0, self._drag_top + dy / span * (1 - view / total))))

    def _jump(self, e):
        total, view = self._metrics()
        if total <= view + 2:
            return
        top = self.canvas.canvasy(e.y)
        frac = max(0.0, min(1.0, top / total - 0.5 * view / total))
        self.canvas.yview_moveto(frac)
        self._update_thumb()


class ChatBox(tk.Frame):
    def __init__(self, master, bg: str | None = None, size: int = 10, **kw):
        bg = bg or C["bg2"]
        super().__init__(master, bg=bg, **kw)
        self.text = tk.Text(
            self,
            bg=bg,
            fg=C["text"],
            bd=0,
            highlightthickness=0,
            wrap="word",
            font=f(size),
            padx=10,
            pady=8,
            spacing1=2,
            spacing3=2,
            state="disabled",
            cursor="arrow",
            width=1,
            height=1,
        )
        self.scroll = ttk.Scrollbar(self, orient="vertical", style="Wolf.Vertical.TScrollbar",
                                    command=self.text.yview)
        self.text.configure(yscrollcommand=self.scroll.set)
        self.text.pack(side="left", fill="both", expand=True)
        self.scroll.pack(side="right", fill="y")
        self.text.tag_configure("sys", foreground=C["dim"], font=f(size - 1))
        self.text.tag_configure("dead", foreground=C["purple"])
        self.text.tag_configure("me", foreground=C["gold"])
        self.text.tag_configure("room", foreground=C["text"])
        self.text.tag_configure("day", foreground=C["text"])
        self._auto = True

    def append(self, prefix: str, body: str, tag: str = "day"):
        self.text.configure(state="normal")
        if prefix:
            self.text.insert("end", prefix, tag)
        self.text.insert("end", body + "\n", tag if tag != "sys" else "sys")
        self.text.see("end")
        self.text.configure(state="disabled")

    def clear(self):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")


class Stepper(tk.Frame):
    def __init__(self, master, value: int, minimum: int, maximum: int, on_change=None, width=170):
        super().__init__(master, bg=bg_of(master))
        self.value = value
        self.minimum = minimum
        self.maximum = maximum
        self.on_change = on_change
        self.minus = RButton(self, "−", self._dec, width=42, height=42, bg=C["card2"], radius=12, size=18)
        self.label = tk.Label(self, text=str(value), bg=bg_of(master), fg=C["text"], font=f(16, True), width=4)
        self.plus = RButton(self, "+", self._inc, width=42, height=42, bg=C["card2"], radius=12, size=18)
        self.minus.pack(side="left")
        self.label.pack(side="left", padx=6)
        self.plus.pack(side="left")

    def _dec(self):
        if self.value > self.minimum:
            self.value -= 1
            self.label.configure(text=str(self.value))
            if self.on_change:
                self.on_change(self.value)

    def _inc(self):
        if self.value < self.maximum:
            self.value += 1
            self.label.configure(text=str(self.value))
            if self.on_change:
                self.on_change(self.value)

    def set(self, value: int):
        self.value = max(self.minimum, min(self.maximum, value))
        self.label.configure(text=str(self.value))
