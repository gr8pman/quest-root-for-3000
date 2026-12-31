import json
import os
import time
import uuid
from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

Window.clearcolor = (0.05, 0.07, 0.09, 1)


def default_state():
    return {
        "branch": "main",
        "branches": {
            "main": {
                "files": {
                    "README.md": "# my-project\n\nEdit files and tap Commit.\n",
                    "app.py": "print('Hello world')\n",
                },
                "commits": [],
            }
        },
    }


class MiniGitHubMobile(App):
    def build(self):
        self.store_path = os.path.join(self.user_data_dir, "repo_data.json")
        self.data = self.load_data()
        self.active_file = None

        root = BoxLayout(orientation="vertical", padding=8, spacing=6)

        top = BoxLayout(size_hint_y=None, height=44, spacing=6)
        self.branch_spinner = Spinner(
            text=self.data["branch"],
            values=list(self.data["branches"].keys()),
            background_normal="",
            background_color=(0.13, 0.15, 0.18, 1),
            color=(0.90, 0.93, 0.95, 1),
        )
        self.branch_spinner.bind(text=self.on_branch_change)
        top.add_widget(self.branch_spinner)

        top.add_widget(self.make_btn("+ Branch", self.prompt_new_branch))
        top.add_widget(self.make_btn("+ File", self.prompt_new_file))
        top.add_widget(self.make_btn("History", self.show_history))
        root.add_widget(top)

        file_scroll = ScrollView(size_hint_y=None, height=44, do_y=False)
        self.file_bar = BoxLayout(
            orientation="horizontal", size_hint_x=None, spacing=6
        )
        self.file_bar.bind(minimum_width=self.file_bar.setter("width"))
        file_scroll.add_widget(self.file_bar)
        root.add_widget(file_scroll)

        self.editor = TextInput(
            multiline=True,
            background_normal="",
            background_active="",
            background_color=(0.08, 0.10, 0.13, 1),
            foreground_color=(0.90, 0.93, 0.95, 1),
            cursor_color=(0.90, 0.93, 0.95, 1),
            font_size="15sp",
        )
        self.editor.bind(text=self.on_edit)
        root.add_widget(self.editor)

        bottom = BoxLayout(size_hint_y=None, height=46, spacing=6)
        self.commit_msg = TextInput(
            hint_text="Commit message",
            multiline=False,
            background_normal="",
            background_active="",
            background_color=(0.08, 0.10, 0.13, 1),
            foreground_color=(0.90, 0.93, 0.95, 1),
        )
        bottom.add_widget(self.commit_msg)

        commit_btn = Button(
            text="Commit",
            size_hint_x=None,
            width=110,
            background_normal="",
            background_color=(0.14, 0.53, 0.21, 1),
            color=(1, 1, 1, 1),
        )
        commit_btn.bind(on_release=self.commit_changes)
        bottom.add_widget(commit_btn)
        root.add_widget(bottom)

        self.refresh_files()
        return root

    def make_btn(self, text, handler, active=False, width=None):
        color = (0.12, 0.44, 0.92, 1) if active else (0.13, 0.15, 0.18, 1)
        btn = Button(
            text=text,
            background_normal="",
            background_color=color,
            color=(0.90, 0.93, 0.95, 1),
            size_hint_x=None if width else 1,
            width=width or 100,
        )
        btn.bind(on_release=handler)
        return btn

    def load_data(self):
        if os.path.exists(self.store_path):
            try:
                with open(self.store_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (OSError, json.JSONDecodeError):
                pass
        return default_state()

    def save_data(self):
        os.makedirs(self.user_data_dir, exist_ok=True)
        with open(self.store_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)

    def current_branch(self):
        return self.data["branches"][self.data["branch"]]

    def refresh_files(self):
        self.file_bar.clear_widgets()
        files = sorted(self.current_branch()["files"].keys())
        if not files:
            self.active_file = None
            self.editor.text = ""
            return
        if self.active_file not in files:
            self.active_file = files[0]
        for name in files:
            btn = self.make_btn(
                name,
                lambda _b, n=name: self.select_file(n),
                active=(name == self.active_file),
                width=max(100, len(name) * 11 + 24),
            )
            self.file_bar.add_widget(btn)
        self.editor.text = self.current_branch()["files"][self.active_file]

    def select_file(self, name):
        self.active_file = name
        self.refresh_files()

    def on_edit(self, _instance, value):
        if self.active_file and self.active_file in self.current_branch()["files"]:
            self.current_branch()["files"][self.active_file] = value
            self.save_data()

    def on_branch_change(self, _spinner, name):
        if name not in self.data["branches"]:
            return
        self.data["branch"] = name
        self.active_file = None
        self.save_data()
        self.refresh_files()

    def prompt_text(self, title, hint, on_confirm):
        box = BoxLayout(orientation="vertical", spacing=8, padding=8)
        field = TextInput(hint_text=hint, multiline=False, size_hint_y=None, height=44)
        ok_btn = self.make_btn("Create", lambda _b: None)
        popup = Popup(title=title, content=box, size_hint=(0.85, 0.32))

        def submit(_btn):
            val = field.text.strip()
            popup.dismiss()
            if val:
                on_confirm(val)

        ok_btn.bind(on_release=submit)
        box.add_widget(field)
        box.add_widget(ok_btn)
        popup.open()

    def prompt_new_file(self, _btn):
        def add(name):
            files = self.current_branch()["files"]
            if name not in files:
                files[name] = ""
            self.active_file = name
            self.save_data()
            self.refresh_files()

        self.prompt_text("New file", "example.py", add)

    def prompt_new_branch(self, _btn):
        def add(name):
            if name in self.data["branches"]:
                return
            cur = self.current_branch()
            self.data["branches"][name] = {
                "files": json.loads(json.dumps(cur["files"])),
                "commits": json.loads(json.dumps(cur["commits"])),
            }
            self.data["branch"] = name
            self.branch_spinner.values = list(self.data["branches"].keys())
            self.branch_spinner.text = name
            self.save_data()
            self.refresh_files()

        self.prompt_text("New branch", "feature-1", add)

    def commit_changes(self, _btn):
        msg = self.commit_msg.text.strip() or "Update files"
        branch = self.current_branch()
        branch["commits"].insert(
            0,
            {
                "id": uuid.uuid4().hex[:7],
                "msg": msg,
                "time": time.strftime("%H:%M:%S"),
                "snapshot": json.loads(json.dumps(branch["files"])),
            },
        )
        self.commit_msg.text = ""
        self.save_data()

    def show_history(self, _btn):
        box = BoxLayout(orientation="vertical", spacing=6, padding=8)
        scroll = ScrollView()
        rows = BoxLayout(orientation="vertical", size_hint_y=None, spacing=6)
        rows.bind(minimum_height=rows.setter("height"))
        popup = Popup(title="Commit history", content=box, size_hint=(0.9, 0.7))

        commits = self.current_branch()["commits"]
        if not commits:
            rows.add_widget(Label(text="No commits yet.", size_hint_y=None, height=40))
        else:
            for c in commits:
                row = BoxLayout(size_hint_y=None, height=44, spacing=6)
                row.add_widget(Label(text=f"{c['id']} {c['msg']} ({c['time']})"))

                def restore(_b, snap=c["snapshot"]):
                    self.current_branch()["files"] = json.loads(json.dumps(snap))
                    self.save_data()
                    self.refresh_files()
                    popup.dismiss()

                row.add_widget(self.make_btn("Restore", restore, width=90))
                rows.add_widget(row)

        scroll.add_widget(rows)
        box.add_widget(scroll)
        popup.open()


if __name__ == "__main__":
    MiniGitHubMobile().run()
