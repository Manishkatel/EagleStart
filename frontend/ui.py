"""Our UI kit - all the small pieces I reuse to build the Figma screens.

Colors/sizes come straight from Figma: white background, black text, 1px black
borders on inputs, and the gold/yellow (#FFD046) for cards, buttons, chips, badges
and the active tab. Figma px are written as dp so it scales on different screens.
"""
import os
from datetime import date, datetime

from kivy.core.text import LabelBase
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import BooleanProperty, ColorProperty, NumericProperty, StringProperty
from kivy.resources import resource_find
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")

YELLOW = (1, 0xD0 / 255, 0x46 / 255, 1)
BLACK = (0, 0, 0, 1)
WHITE = (1, 1, 1, 1)
CLEAR = (0, 0, 0, 0)
MUTED = (0, 0, 0, 0.45)


def asset(name):
    return os.path.join(ASSETS, name)


def register_fonts():
    """Figma uses Inter. If the Inter .ttf files are in assets/fonts I use those, otherwise
    Segoe UI on Windows (looks close), otherwise the Roboto that comes with Kivy."""
    fonts = os.path.join(ASSETS, "fonts")
    win = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    roboto = resource_find("data/fonts/Roboto-Regular.ttf")
    roboto_bold = resource_find("data/fonts/Roboto-Bold.ttf")
    wanted = {
        "Regular": ("Inter-Regular.ttf", "segoeui.ttf", roboto),
        "Medium": ("Inter-Medium.ttf", "segoeui.ttf", roboto),
        "SemiBold": ("Inter-SemiBold.ttf", "seguisb.ttf", roboto_bold),
        "Bold": ("Inter-Bold.ttf", "segoeuib.ttf", roboto_bold),
    }
    for name, (inter, segoe, fallback) in wanted.items():
        for path in (os.path.join(fonts, inter), os.path.join(win, segoe), fallback):
            if path and os.path.exists(path):
                LabelBase.register(name=name, fn_regular=path)
                break


# ===== formatting =====

def to_date(value):
    if not value:
        return None
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def fmt_long(value):
    d = to_date(value)
    return f"{d:%B} {d.day}, {d.year}" if d else ""


def fmt_short(value):
    d = to_date(value)
    return f"{d:%b} {d.day}" if d else ""


def parse_user_date(text):
    """Lets people type the date a few different ways. Returns YYYY-MM-DD or raises ValueError."""
    text = (text or "").strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%B %d, %Y", "%b %d, %Y", "%B %d %Y", "%b %d %Y", "%m/%d/%Y", "%m/%d/%y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError("Enter a date like August 20, 2026")


KV = """
<Box>:
    canvas.before:
        Color:
            rgba: self.bg
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [min(self.radius, self.height / 2, self.width / 2)]
        Color:
            rgba: self.border if self.border_width else (0, 0, 0, 0)
        Line:
            width: max(self.border_width, 1)
            rounded_rectangle: (self.x + .5, self.y + .5, max(self.width - 1, 1), max(self.height - 1, 1), max(min(self.radius, self.height / 2 - 1, self.width / 2 - 1), 1))

<T>:
    color: 0, 0, 0, 1
    font_name: "Regular"
    font_size: dp(13)
    size_hint_y: None
    height: self.texture_size[1]
    text_size: self.width, None
    halign: "left"
    valign: "middle"
    line_height: 1.15

<TFit>:
    color: 0, 0, 0, 1
    font_name: "Regular"
    font_size: dp(13)
    size_hint: None, None
    size: self.texture_size

<Input>:
    background_normal: ""
    background_active: ""
    background_color: 0, 0, 0, 0
    foreground_color: 0, 0, 0, 1
    cursor_color: 0, 0, 0, 1
    hint_text_color: 0, 0, 0, .45
    font_name: "Regular"
    font_size: dp(14)
    write_tab: False

<Spacer>:
    size_hint_y: None
    height: 0
"""


class Box(BoxLayout):
    """BoxLayout that can have a background, a 1px border and rounded corners (basically a Figma frame)."""
    bg = ColorProperty(CLEAR)
    border = ColorProperty(CLEAR)
    border_width = NumericProperty(0)
    radius = NumericProperty(0)


class Tap(ButtonBehavior, Box):
    """Box you can tap. It fades a bit while pressed so you know it worked."""

    def on_state(self, _, state):
        self.opacity = 0.75 if state == "down" else 1


class T(Label):
    """Text that wraps and grows to fit."""


class TFit(Label):
    """Text that is only as big as the words (for rows, pills and badges)."""


class Input(TextInput):
    pass


class Spacer(Widget):
    pass


Builder.load_string(KV)


def text(value, size=13, weight="Regular", fit=False, **kw):
    cls = TFit if fit else T
    kw.setdefault("pos_hint", {"center_y": .5})  # vertically centred inside horizontal rows
    return cls(text=str(value), font_size=dp(size), font_name=weight, **kw)


def icon(name, size, **kw):
    kw.setdefault("size_hint", (None, None))
    kw.setdefault("pos_hint", {"center_y": .5})
    return Image(source=asset(name), size=(dp(size), dp(size)), fit_mode="contain", mipmap=True, **kw)


def eagle(width, height):
    return Image(source=asset("eagle.png"), size_hint=(None, None), size=(dp(width), dp(height)),
                 fit_mode="contain", mipmap=True)


def gap(height):
    return Spacer(height=dp(height))


def hfill():
    return Widget(size_hint_x=1)


def row(*children, spacing=8, height=None, align_center=True, **kw):
    """Puts widgets side by side. Height follows the tallest one unless I give a height."""
    r = BoxLayout(orientation="horizontal", spacing=dp(spacing), size_hint_y=None, **kw)
    for c in children:
        r.add_widget(c)
    if height is not None:
        r.height = dp(height)
    else:
        def fit(*_):
            pad = r.padding[1] + r.padding[3] if len(r.padding) == 4 else 0
            r.height = max([c.height for c in r.children if c.size_hint_y is None] + [0]) + pad
        for c in r.children:
            c.bind(height=fit)
        fit()
    return r


def column(*children, spacing=0, cls=BoxLayout, **kw):
    """Stacks widgets on top of each other and grows to fit them."""
    c = cls(orientation="vertical", spacing=dp(spacing), size_hint_y=None, **kw)
    c.bind(minimum_height=c.setter("height"))
    for child in children:
        c.add_widget(child)
    return c


def card(*children, padding=(16, 14), spacing=0, bg=WHITE, border=YELLOW, radius=16, on_press=None, **kw):
    """The yellow outlined card we use on pretty much every screen."""
    cls = Tap if on_press else Box
    px, py = padding
    c = cls(orientation="vertical", size_hint_y=None, padding=[dp(px), dp(py)], spacing=dp(spacing),
            bg=bg, border=border, border_width=1 if border != CLEAR else 0, radius=dp(radius), **kw)
    c.bind(minimum_height=c.setter("height"))
    for child in children:
        c.add_widget(child)
    if on_press:
        c.bind(on_release=lambda *_: on_press())
    return c


def primary_button(label, on_press, height=50, radius=14, size=15):
    b = Tap(size_hint_y=None, height=dp(height), bg=YELLOW, radius=dp(radius))
    b.add_widget(text(label, size, "Bold", halign="center"))
    b.bind(on_release=lambda *_: on_press())
    return b


def secondary_button(label, on_press, height=50):
    b = Tap(size_hint_y=None, height=dp(height), bg=WHITE, border=BLACK, border_width=1, radius=dp(14))
    b.add_widget(text(label, 15, "Bold", halign="center"))
    b.bind(on_release=lambda *_: on_press())
    return b


def link(label, on_press, size=13, weight="Bold", halign="center"):
    b = Tap(size_hint_y=None, padding=[0, dp(3)])
    t = text(label, size, weight, halign=halign)
    b.add_widget(t)
    t.bind(height=lambda *_: setattr(b, "height", t.height + dp(6)))
    b.bind(on_release=lambda *_: on_press())
    return b


def text_link(label, on_press, size=12, weight="SemiBold"):
    """Small link on the right of a section title, like "3 tasks" or "All 4 →"."""
    b = Tap(size_hint=(None, None))
    t = text(label, size, weight, fit=True)
    b.add_widget(t)
    t.bind(size=lambda *_: setattr(b, "size", t.size))
    b.size = t.size
    b.bind(on_release=lambda *_: on_press())
    return b


def badge(label, filled=False):
    """Little badge for statuses ("Not started", "Pending", "1 reply") and topics."""
    t = text(label, 10, "Bold", fit=True)
    b = Box(size_hint=(None, None), padding=[dp(8), dp(2)], bg=YELLOW if filled else WHITE,
            border=YELLOW, border_width=1, radius=dp(10))
    b.add_widget(t)
    t.bind(size=lambda *_: setattr(b, "size", (t.width + dp(16), t.height + dp(4))))
    b.size = (t.width + dp(16), t.height + dp(4))
    return b


def chip(label, active, on_press):
    """Filter pill like "All 8", "To do 3" or "Housing"."""
    t = text(label, 11.5, "Bold" if active else "SemiBold", fit=True)
    c = Tap(size_hint=(None, None), height=dp(29), padding=[dp(12), 0], bg=YELLOW if active else WHITE,
            border=YELLOW, border_width=1, radius=dp(15))
    c.add_widget(t)
    t.bind(width=lambda *_: setattr(c, "width", t.width + dp(24)))
    c.width = t.width + dp(24)
    c.bind(on_release=lambda *_: on_press())
    return c


def chips(items, active, on_select):
    """Row of filter pills. items is a list of (key, label)."""
    r = BoxLayout(orientation="horizontal", spacing=dp(6), size_hint_y=None, height=dp(29))
    for key, label in items:
        r.add_widget(chip(label, key == active, lambda k=key: on_select(k)))
    r.add_widget(hfill())
    return r


def avatar(initials, size=38, bg=YELLOW, font=11):
    a = Box(size_hint=(None, None), size=(dp(size), dp(size)), bg=bg, radius=dp(size / 2))
    a.add_widget(text(initials, font, "Bold", halign="center"))
    return a


def progress_bar(fraction, color=BLACK, height=6, track=CLEAR):
    """Progress bar - fills `fraction` of the width (0 to 1)."""
    holder = Box(size_hint_y=None, height=dp(height), bg=track, radius=dp(4))
    fill = Box(size_hint=(None, 1), bg=color, radius=dp(4))
    holder.add_widget(fill)
    holder.add_widget(Widget())
    fraction = max(0.0, min(1.0, fraction))
    holder.bind(width=lambda *_: setattr(fill, "width", holder.width * fraction))
    return holder


def section_header(title, action_label=None, on_action=None):
    left = text(title, 16, "Bold", fit=True)
    parts = [left, hfill()]
    if action_label:
        parts.append(text_link(action_label, on_action))
    return row(*parts)


def divider(color=BLACK):
    return Box(size_hint_y=None, height=1, bg=color)


def segmented(options, active, on_select, outlined=True, height=50):
    """The Student | Mentor | Admin picker. Also used for the task status picker."""
    if outlined:
        seg = Box(size_hint_y=None, height=dp(height), padding=dp(4), spacing=dp(4),
                  border=BLACK, border_width=1, radius=dp(12))
    else:
        seg = Box(size_hint_y=None, height=dp(height), spacing=dp(10))
    for key, label in options:
        on = key == active
        opt = Tap(bg=YELLOW if on else CLEAR, radius=dp(9))
        if not outlined:
            # on the task status picker the selected one is just a small yellow pill (no outline), like in Figma
            opt = Tap(bg=CLEAR)
            pill = Box(size_hint=(1, None), height=dp(22), pos_hint={"center_y": .5},
                       bg=YELLOW if on else CLEAR, radius=dp(9))
            pill.add_widget(text(label, 11.5, "Bold" if on else "SemiBold", halign="center"))
            opt.add_widget(pill)
        else:
            opt.add_widget(text(label, 13, "Bold" if on else "SemiBold", halign="center"))
        opt.bind(on_release=lambda *_, k=key: on_select(k))
        seg.add_widget(opt)
    return seg


class Field(BoxLayout):
    """A label with an input box under it (University email, Password, Notes...)."""

    value = StringProperty("")

    def __init__(self, label, value="", hint="", password=False, multiline=False, height=50,
                 trailing_icon=None, readonly=False, on_text=None, **kw):
        super().__init__(orientation="vertical", size_hint_y=None, spacing=dp(7), **kw)
        if label:
            self.add_widget(text(label, 12.5, "SemiBold"))
        frame = Box(size_hint_y=None, height=dp(height), padding=[dp(14), 0, dp(14), 0], spacing=dp(8),
                    border=BLACK, border_width=1, radius=dp(12))
        self.input = Input(text=value or "", hint_text=hint, password=password, multiline=multiline,
                           readonly=readonly)
        if multiline:
            self.input.padding = [0, dp(12), 0, dp(12)]
        else:
            self.input.bind(height=self._center, line_height=self._center)
        frame.add_widget(self.input)
        if trailing_icon:
            ic = icon(trailing_icon, 18, pos_hint={"center_y": .5})
            frame.add_widget(ic)
        self.add_widget(frame)
        self.bind(minimum_height=self.setter("height"))
        if on_text:
            self.input.bind(text=lambda _, v: on_text(v))

    def _center(self, *_):
        pad = max((self.input.height - self.input.line_height) / 2, 0)
        self.input.padding = [0, pad, 0, pad]

    @property
    def text(self):
        return self.input.text.strip()

    @text.setter
    def text(self, v):
        self.input.text = v


def search_box(on_press=None, field=None):
    """The search bar. On list screens it's really a button that opens the search screen."""
    if field is None:
        b = Tap(size_hint_y=None, height=dp(44), padding=[dp(14), 0], spacing=dp(8),
                border=BLACK, border_width=1, radius=dp(12))
        b.add_widget(icon("search.png", 17, pos_hint={"center_y": .5}))
        b.add_widget(text("Search", 13.5))
        b.bind(on_release=lambda *_: on_press())
        return b
    return field


def checkbox_row(label, checked, on_toggle, strike=False, size=13, icon_size=19, spacing=12):
    b = Tap(size_hint_y=None, height=dp(icon_size + 12), spacing=dp(spacing))
    b.add_widget(icon("box_checked.png" if checked else "box_empty.png", icon_size, pos_hint={"center_y": .5}))
    t = text(label, size, strikethrough=strike and checked)
    t.pos_hint = {"center_y": .5}
    b.add_widget(t)
    b.bind(on_release=lambda *_: on_toggle())
    return b


def error_text(message):
    return text(message, 12, "SemiBold", color=(0.75, 0.1, 0.1, 1))


def success_block(heading, message):
    """Yellow check circle with a heading and one line under it (for the "done" screens)."""
    circle = Box(size_hint=(None, None), size=(dp(48), dp(48)), bg=YELLOW, radius=dp(24),
                 padding=dp(14), pos_hint={"center_x": .5})
    circle.add_widget(icon("res_check.png", 20, pos_hint={"center_x": .5, "center_y": .5}))
    return column(gap(24), circle, gap(12), text(heading, 15, "Bold", halign="center"), gap(6),
                  text(message, 12, halign="center"), gap(12))
