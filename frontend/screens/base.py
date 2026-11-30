"""Base layout every screen uses: header on top, scrolling content, tab bar at the bottom."""
from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from api import ApiError
from ui import (
    BLACK, CLEAR, WHITE, YELLOW, Box, Tap, column, eagle, gap, hfill, icon, row, text,
)

# bottom tabs for each role: (key, label, icon, screen it opens)
NAV = {
    "student": [("home", "Home", "nav_home", "s_home"), ("tasks", "Tasks", "nav_tasks", "s_tasks"),
                ("mentor", "Mentor", "nav_mentor", "s_inbox"), ("library", "Library", "nav_library", "library"),
                ("profile", "Profile", "nav_profile", "profile")],
    "mentor": [("home", "Home", "nav_home", "m_home"), ("students", "Students", "nav_students", "m_students"),
               ("questions", "Questions", "nav_questions", "m_questions"),
               ("library", "Library", "nav_library", "library"), ("profile", "Profile", "nav_profile", "profile")],
    "admin": [("home", "Home", "nav_home", "a_home"), ("manage", "Manage", "nav_manage", "a_manage"),
              ("people", "People", "nav_people", "a_people"), ("library", "Library", "nav_library", "library"),
              ("profile", "Profile", "nav_profile", "profile")],
}


def app():
    return App.get_running_app()


class TabBar(Box):
    """The bottom tab bar - thin yellow line on top and a yellow pill behind the tab you're on."""

    def __init__(self, role, active, **kw):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(70),
                         padding=[dp(6), dp(8), dp(6), dp(8)], bg=WHITE, **kw)
        with self.canvas.before:
            from kivy.graphics import Color, Rectangle
            Color(*YELLOW)
            self._rule = Rectangle()
        self.bind(pos=self._place_rule, size=self._place_rule)
        for key, label, ic, screen in NAV[role]:
            on = key == active
            item = Tap(orientation="vertical", spacing=dp(3))
            pill = Box(size_hint=(None, None), size=(dp(48), dp(28)), radius=dp(14),
                       bg=YELLOW if on else CLEAR, pos_hint={"center_x": .5})
            pill.add_widget(Widget())
            pill.add_widget(icon(ic + ".png", 20, pos_hint={"center_y": .5}))
            pill.add_widget(Widget())
            item.add_widget(pill)
            item.add_widget(text(label, 11, "Bold" if on else "Medium", halign="center"))
            item.add_widget(Widget())
            item.bind(on_release=lambda *_, s=screen: app().switch_tab(s))
            self.add_widget(item)

    def _place_rule(self, *_):
        self._rule.pos = (self.x, self.top - 1)
        self._rule.size = (self.width, 1)


class AppScreen(Screen):
    """Base class for all our screens. Each screen sets `tab` and writes its own build(params)."""

    tab = None          # which tab is highlighted; None hides the tab bar
    scroll = True

    def __init__(self, **kw):
        super().__init__(**kw)
        self.params = {}
        self.root_box = BoxLayout(orientation="vertical")
        self.header_box = column()
        self.body = column(spacing=12, padding=[dp(20), dp(4), dp(20), dp(16)])
        self.scroller = ScrollView(do_scroll_x=False, bar_width=dp(3), bar_color=YELLOW,
                                   bar_inactive_color=(*YELLOW[:3], .4))
        self.scroller.add_widget(self.body)
        self.nav_box = BoxLayout(size_hint_y=None, height=0)
        self.root_box.add_widget(self.header_box)
        self.root_box.add_widget(self.scroller)
        self.root_box.add_widget(self.nav_box)
        self.add_widget(self.root_box)

    # -- screen lifecycle
    def on_pre_enter(self, *_):
        self.refresh()

    def refresh(self, scroll_top=True):
        self.header_box.clear_widgets()
        self.body.clear_widgets()
        self.nav_box.clear_widgets()
        self.nav_box.height = 0
        tab = self.params.get("tab", self.tab)
        user = app().user
        if tab and user:
            self.nav_box.height = dp(70)
            self.nav_box.add_widget(TabBar(user["role"], tab))
        try:
            self.build(self.params)
        except ApiError as e:
            app().toast(e.message)
            if e.status == 401:
                app().sign_out(call_api=False)
        if scroll_top:
            self.scroller.scroll_y = 1

    def build(self, params):
        raise NotImplementedError

    # -- little helpers the screens use
    def add(self, *widgets):
        for w in widgets:
            self.body.add_widget(w)

    def set_header(self, widget):
        self.header_box.add_widget(widget)

    def title_header(self, title, right=None, logo_left=False, kicker=None):
        """Header for the main tab screens, e.g. "Tasks", "Ask a Mentor", "Hello, Chakiya"."""
        left = []
        if logo_left:
            left.append(eagle(44, 26))
        if kicker:
            title_w = column(text(kicker, 11, "SemiBold"), text(title, 24, "Bold"))
        else:
            title_w = text(title, 24, "Bold")
        title_w.size_hint_x = 1
        parts = left + [title_w]
        if right is not None:
            parts.append(right)
        r = row(*parts, spacing=10, padding=[dp(20), dp(16), dp(20), dp(12)])
        r.height = max(r.height, dp(62))
        self.set_header(r)

    def sub_header(self, title, right=None, kicker=True):
        """Header for screens you go into: back arrow, small eagle + EAGLESTART, then the title."""
        back = Tap(size_hint=(None, None), size=(dp(36), dp(40)))
        back.add_widget(icon("back.png", 22, pos_hint={"center_y": .5}))
        back.bind(on_release=lambda *_: app().back())
        if kicker:
            brand = row(eagle(44, 26), text("EAGLESTART", 10, "Bold", fit=True, pos_hint={"center_y": .5}),
                        hfill(), spacing=6, height=26)
            title_w = column(brand, text(title, 24, "Bold"))
        else:
            title_w = text(title, 24, "Bold")
        title_w.size_hint_x = 1
        parts = [back, title_w]
        if right is not None:
            parts.append(right)
        r = row(*parts, spacing=8, padding=[dp(20), dp(12), dp(20), dp(12)])
        back.pos_hint = {"center_y": .5}
        self.set_header(r)

    def icon_button(self, name, on_press, filled=False, size=20):
        b = Tap(size_hint=(None, None), size=(dp(40), dp(40)), radius=dp(12), bg=YELLOW if filled else CLEAR,
                pos_hint={"center_y": .5})
        b.add_widget(Widget())
        b.add_widget(icon(name, size, pos_hint={"center_y": .5}))
        b.add_widget(Widget())
        b.bind(on_release=lambda *_: on_press())
        return b


class DoneScreen(AppScreen):
    """The "it worked" screen we show after an action (Question sent, Password updated, Mentor assigned...)."""

    screen_name = "done"

    def build(self, p):
        from ui import primary_button, success_block
        self.sub_header(p.get("title", ""))
        self.add(success_block(p.get("heading", "Done"), p.get("message", "")))
        target = p.get("target")
        target_params = p.get("target_params", {})
        self.add(primary_button(p.get("button", "Done"),
                                lambda: app().go_back_to(target, **target_params) if target else app().back()))
