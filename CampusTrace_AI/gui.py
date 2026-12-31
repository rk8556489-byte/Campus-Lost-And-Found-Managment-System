import csv
import tkinter as tk
import uuid
from datetime import date, datetime
from pathlib import Path
from shutil import copy2
from tkinter import ttk, messagebox, filedialog

from analytics import summarize
from database import Database
from matching import find_matches, calculate_match
from sample_data import add_sample_data

INK, INK2, PAPER, WHITE = "#12372f", "#1d4c41", "#f2f5f1", "#ffffff"
TAG, LOST, FOUND = "#f2b632", "#c4492f", "#1f7a58"
TEXT, MUTED, LINE = "#1e2b27", "#66756f", "#dbe3dd"
CATEGORIES = ["Electronics", "Accessories", "Documents", "Stationery",
              "Personal Items", "Clothing", "Other"]


def font(size=10, bold=False):
    return ("Segoe UI", size, "bold") if bold else ("Segoe UI", size)


def label(parent, text="", size=10, bold=False, fg=TEXT, **kw):
    kw.setdefault("bg", parent["bg"])
    return tk.Label(parent, text=text, font=font(size, bold), fg=fg, **kw)


def card(parent, **kw):
    return tk.Frame(parent, bg=WHITE, highlightbackground=LINE, highlightthickness=1, **kw)


def button(parent, text, command, bg=INK, fg=WHITE, hover=INK2):
    b = tk.Button(parent, text=text, command=command, bg=bg, fg=fg, font=font(10, True),
                  activebackground=hover, activeforeground=fg, relief="flat", bd=0,
                  padx=18, pady=9, cursor="hand2")
    b.bind("<Enter>", lambda _: b.config(bg=hover))
    b.bind("<Leave>", lambda _: b.config(bg=bg))
    return b


def soft_button(parent, text, command):
    return button(parent, text, command, "#e3ebe5", INK, "#d3e0d7")


def entry(parent, variable, **kw):
    return tk.Entry(parent, textvariable=variable, font=font(11), relief="flat", bg=WHITE,
                    fg=TEXT, insertbackground=INK, highlightthickness=1,
                    highlightbackground=LINE, highlightcolor=TAG, **kw)


def draw_tag(parent, width, height, bg):
    """A luggage-tag shape, the visual signature of the app."""
    c = tk.Canvas(parent, width=width, height=height, bg=bg, highlightthickness=0)
    c.create_polygon(34, 4, width - 4, 4, width - 4, height - 4, 34, height - 4,
                     4, height - 34, 4, 34, fill=TAG, outline="")
    c.create_oval(18, height / 2 - 8, 34, height / 2 + 8, fill=bg, outline=INK, width=2)
    return c


class CampusTraceApp:
    def __init__(self, root):
        self.root = root
        self.db = Database()
        self.user = None
        self.photos = {}
        root.title("CampusTrace AI | Campus Lost & Found")
        root.geometry("1200x780")
        root.minsize(1040, 680)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", rowheight=34, font=font(10), background=WHITE,
                        fieldbackground=WHITE, foreground=TEXT, borderwidth=0)
        style.configure("Treeview.Heading", font=font(10, True), background="#e3ebe5",
                        foreground=INK, padding=9, relief="flat")
        style.map("Treeview", background=[("selected", "#fbe6b5")],
                  foreground=[("selected", INK)])
        style.configure("TCombobox", padding=7, fieldbackground=WHITE)
        self.show_login()

    def clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def photo(self, path, size):
        """Return a thumbnail, or None when there is no readable picture."""
        if not path:
            return None
        key = (path, size)
        if key not in self.photos:
            try:
                from PIL import Image, ImageTk
                with Image.open(path) as img:
                    img = img.convert("RGB")
                    img.thumbnail(size)
                    self.photos[key] = ImageTk.PhotoImage(img)
            except (OSError, ImportError):
                return None
        return self.photos[key]

    # ---------- Sign in ----------
    def show_login(self):
        self.clear()
        self.root.configure(bg=INK)
        shell = tk.Frame(self.root, bg=INK)
        shell.place(relx=.5, rely=.5, anchor="center")
        tag = draw_tag(shell, 430, 440, INK)
        tag.pack(side="left", padx=(0, 50))
        tag.create_text(64, 140, text="Campus\nTrace", anchor="w", fill=INK, font=font(46, True))
        tag.create_text(68, 285, text="Lost it on campus?\nLet’s trace it back to you.",
                        anchor="w", fill=INK, font=font(14))
        form = tk.Frame(shell, bg=WHITE, padx=40, pady=38)
        form.pack(side="left")
        label(form, "Sign in", 24, True, INK).pack(anchor="w")
        label(form, "Manage lost and found reports.", fg=MUTED).pack(anchor="w", pady=(2, 16))
        self.login_user = tk.StringVar(value="admin")
        self.login_pass = tk.StringVar(value="admin123")
        for text, var, show in [("Username", self.login_user, ""),
                                ("Password", self.login_pass, "•")]:
            label(form, text, 10, True).pack(anchor="w", pady=(8, 4))
            box = entry(form, var, width=30, show=show)
            box.pack(ipady=7)
            box.bind("<Return>", lambda _: self.login())
        button(form, "Sign in", self.login).pack(fill="x", pady=(22, 12))
        label(form, "Admin: admin / admin123\nStudent: student / student123", 9,
              fg=MUTED, justify="left").pack(anchor="w")

    def login(self):
        user = self.db.authenticate(self.login_user.get(), self.login_pass.get())
        if not user:
            messagebox.showerror("Login failed", "Incorrect username or password.")
            return
        self.user = user
        self.show_main()

    # ---------- Main window with sidebar ----------
    def show_main(self):
        self.clear()
        self.root.configure(bg=PAPER)
        side = tk.Frame(self.root, bg=INK, width=220)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        label(side, "CampusTrace", 19, True, WHITE).pack(anchor="w", padx=22, pady=(26, 0))
        label(side, "Lost and found", 10, fg=TAG).pack(anchor="w", padx=22, pady=(0, 24))
        body = tk.Frame(self.root, bg=PAPER)
        body.pack(side="left", fill="both", expand=True, padx=28, pady=20)
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        self.pages, self.nav = {}, {}
        for name, build in [("Dashboard", self.build_dashboard),
                            ("Report an item", self.build_report),
                            ("All records", self.build_records),
                            ("AI matching", self.build_matches),
                            ("Analytics", self.build_analytics)]:
            page = tk.Frame(body, bg=PAPER)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[name] = page
            nav = tk.Button(side, text=name, anchor="w", relief="flat", bd=0, font=font(11, True),
                            padx=22, pady=11, cursor="hand2",
                            command=lambda n=name: self.show_page(n))
            nav.pack(fill="x")
            self.nav[name] = nav
            build(page)
        button(side, "Log out", self.show_login, INK, "#f3c9bf", INK2).pack(
            side="bottom", fill="x", pady=(0, 12))
        button(side, "Load demo data", self.load_demo, INK2, WHITE, "#2a6456").pack(
            side="bottom", fill="x", padx=18, pady=8)
        label(side, f"{self.user['full_name']}\n{self.user['role'].title()}", 10,
              fg="#bcd3cb", justify="left").pack(side="bottom", anchor="w", padx=22)
        self.show_page("Dashboard")

    def show_page(self, name):
        self.pages[name].tkraise()
        for key, nav in self.nav.items():
            on = key == name
            nav.config(bg=TAG if on else INK, fg=INK if on else WHITE,
                       activebackground=TAG if on else INK2,
                       activeforeground=INK if on else WHITE)
        if name == "Analytics":
            self.root.update_idletasks()
            self.refresh_analytics()

    def heading(self, parent, title, subtitle):
        label(parent, title, 23, True, INK).pack(anchor="w")
        label(parent, subtitle, fg=MUTED).pack(anchor="w", pady=(0, 14))

    def tree(self, parent, columns, height=10):
        t = ttk.Treeview(parent, columns=[c[0] for c in columns], show="headings", height=height)
        for key, text, width in columns:
            t.heading(key, text=text, anchor="w")
            t.column(key, width=width, minwidth=40)
        t.tag_configure("Lost", foreground=LOST)
        t.tag_configure("Found", foreground=FOUND)
        t.tag_configure("Recovered", foreground=MUTED)
        return t

    # ---------- Dashboard ----------
    def build_dashboard(self, page):
        self.heading(page, f"Hello, {self.user['full_name']}", "Here is what is happening on campus.")
        self.stats = tk.Frame(page, bg=PAPER)
        self.stats.pack(fill="x")
        actions = tk.Frame(page, bg=PAPER)
        actions.pack(fill="x", pady=18)
        button(actions, "Report an item", lambda: self.show_page("Report an item"),
               TAG, INK, "#e2a520").pack(side="left")
        soft_button(actions, "Find matches", lambda: self.show_page("AI matching")).pack(
            side="left", padx=10)
        label(page, "Latest reports", 14, True, INK).pack(anchor="w", pady=(0, 8))
        self.recent = self.tree(page, [("type", "Type", 90), ("title", "Item", 220),
                                       ("location", "Location", 220), ("date", "Date", 110),
                                       ("status", "Status", 100)], 8)
        self.recent.pack(fill="both", expand=True)
        self.refresh_dashboard()

    def refresh_dashboard(self):
        for w in self.stats.winfo_children():
            w.destroy()
        counts = self.db.dashboard_counts()
        for key, text, color in [("total", "Total reports", INK), ("lost", "Lost items", LOST),
                                 ("found", "Found items", FOUND), ("recovered", "Recovered", "#2867a8"),
                                 ("matches", "Saved matches", "#a66f00")]:
            box = card(self.stats)
            box.pack(side="left", fill="x", expand=True, padx=(0, 10))
            tk.Frame(box, bg=color, width=6).pack(side="left", fill="y")
            label(box, str(counts[key]), 28, True, color).pack(anchor="w", padx=14, pady=(10, 0))
            label(box, text, fg=MUTED).pack(anchor="w", padx=14, pady=(0, 12))
        self.recent.delete(*self.recent.get_children())
        for i in self.db.get_items()[:8]:
            kind = i["report_type"].title()
            self.recent.insert("", "end", tags=(kind,), values=(
                kind, i["title"], i["location"], i["report_date"], i["status"]))

    # ---------- Report form ----------
    def build_report(self, page):
        self.heading(page, "Report an item", "All fields are required. A picture is optional.")
        bar = tk.Frame(page, bg=PAPER)
        bar.pack(side="bottom", fill="x", pady=(12, 0))
        button(bar, "Submit report", self.submit_report).pack(side="right")
        form = card(page, padx=26, pady=18)
        form.pack(fill="both", expand=True)
        form.columnconfigure((0, 1), weight=1, uniform="f")
        self.report_type = tk.StringVar(value="lost")
        switch = tk.Frame(form, bg=WHITE)
        switch.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        for value, text, color in [("lost", "I lost something", LOST),
                                   ("found", "I found something", FOUND)]:
            tk.Radiobutton(switch, text=text, value=value, variable=self.report_type,
                           indicatoron=False, font=font(11, True), bg="#e9eeea", fg=TEXT,
                           selectcolor=color, relief="flat", bd=0, padx=20, pady=9,
                           cursor="hand2", command=self.color_switch).pack(side="left", padx=(0, 6))
        self.switch = switch
        self.color_switch()
        self.vars = {k: tk.StringVar() for k in
                     ["title", "category", "location", "report_date", "contact_name", "contact_info"]}
        self.vars["category"].set("Electronics")
        self.vars["report_date"].set(date.today().isoformat())
        self.vars["contact_name"].set(self.user["full_name"])
        fields = [("title", "Item title"), ("category", "Category"),
                  ("location", "Campus location"), ("report_date", "Date (YYYY-MM-DD)"),
                  ("contact_name", "Contact name"), ("contact_info", "Contact email or phone")]
        for n, (key, text) in enumerate(fields):
            cell = tk.Frame(form, bg=WHITE)
            cell.grid(row=1 + n // 2, column=n % 2, sticky="ew", padx=(0, 16), pady=5)
            label(cell, text, 10, True).pack(anchor="w", pady=(0, 3))
            if key == "category":
                ttk.Combobox(cell, textvariable=self.vars[key], values=CATEGORIES,
                             font=font(10)).pack(fill="x")
            else:
                entry(cell, self.vars[key]).pack(fill="x", ipady=5)
        label(form, "Description", 10, True).grid(row=4, column=0, sticky="w", pady=(8, 3))
        label(form, "Item picture", 10, True).grid(row=4, column=1, sticky="w", pady=(8, 3))
        self.description_text = tk.Text(form, height=5, width=30, wrap="word", font=font(11),
                                        relief="flat", highlightthickness=1,
                                        highlightbackground=LINE, highlightcolor=TAG)
        self.description_text.grid(row=5, column=0, sticky="nsew", padx=(0, 16))
        picture = tk.Frame(form, bg=PAPER)
        picture.grid(row=5, column=1, sticky="nsew", padx=(0, 16))
        self.image_path = ""
        soft_button(picture, "Choose picture", self.choose_report_image).pack(
            side="left", padx=12, pady=12)
        self.preview = label(picture, "No picture selected", fg=MUTED)
        self.preview.pack(side="left", padx=8)

    def color_switch(self):
        for b in self.switch.winfo_children():
            b.config(fg=WHITE if b.cget("value") == self.report_type.get() else TEXT)

    def choose_report_image(self):
        path = filedialog.askopenfilename(title="Select item picture", filetypes=[
            ("Image files", "*.png *.jpg *.jpeg *.jfif *.bmp *.gif *.webp"), ("All files", "*.*")])
        if path:
            self.image_path = path
            thumb = self.photo(path, (170, 100))
            self.preview.config(image=thumb or "", text="" if thumb else Path(path).name)

    def submit_report(self):
        data = {k: v.get().strip() for k, v in self.vars.items()}
        data["report_type"] = self.report_type.get()
        data["description"] = self.description_text.get("1.0", "end").strip()
        if not all(data.values()):
            messagebox.showwarning("Missing information", "Please complete every field.")
            return
        try:
            datetime.strptime(data["report_date"], "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Invalid date", "Use date format YYYY-MM-DD.")
            return
        try:
            data["image_path"] = None
            if self.image_path:
                source = Path(self.image_path)
                folder = Path(self.db.db_path).parent / "uploads"
                folder.mkdir(parents=True, exist_ok=True)
                stored = folder / f"item_{uuid.uuid4().hex[:12]}{source.suffix.lower()}"
                copy2(source, stored)
                data["image_path"] = str(stored)
            self.db.add_item(data)
        except Exception as exc:
            messagebox.showerror("Could not save", str(exc))
            return
        for key in ["title", "location", "contact_info"]:
            self.vars[key].set("")
        self.description_text.delete("1.0", "end")
        self.image_path = ""
        self.preview.config(image="", text="No picture selected")
        self.refresh_all()
        messagebox.showinfo("Report submitted", "Your item report has been saved.")

    # ---------- Records ----------
    def build_records(self, page):
        self.heading(page, "All records", "Search as you type. Select a row to see its details.")
        controls = tk.Frame(page, bg=PAPER)
        controls.pack(fill="x", pady=(0, 10))
        self.search_var = tk.StringVar()
        self.filter_var = tk.StringVar(value="All")
        entry(controls, self.search_var, width=34).pack(side="left", ipady=6)
        box = ttk.Combobox(controls, textvariable=self.filter_var, state="readonly", width=12,
                           values=["All", "Lost", "Found", "Recovered"])
        box.pack(side="left", padx=10)
        box.bind("<<ComboboxSelected>>", lambda _: self.refresh_records())
        self.search_var.trace_add("write", lambda *_: self.refresh_records())
        soft_button(controls, "Export CSV", self.export_csv).pack(side="right")
        actions = tk.Frame(page, bg=PAPER)
        actions.pack(side="bottom", fill="x", pady=(10, 0))
        button(actions, "Mark as recovered", self.mark_recovered, FOUND, WHITE, INK2).pack(side="left")
        if self.user["role"] == "admin":
            button(actions, "Delete", self.delete_selected, LOST, WHITE, "#a33a23").pack(
                side="left", padx=10)
        detail = card(page, height=130)
        detail.pack(side="bottom", fill="x", pady=(10, 0))
        detail.pack_propagate(False)
        self.detail_image = label(detail, "", fg=MUTED)
        self.detail_image.pack(side="left", padx=14)
        self.detail_text = label(detail, "No record selected", justify="left",
                                 anchor="w", wraplength=600)
        self.detail_text.pack(side="left", fill="x")
        self.records_tree = self.tree(page, [
            ("id", "ID", 45), ("type", "Type", 70), ("title", "Item", 170),
            ("category", "Category", 120), ("location", "Location", 160),
            ("date", "Date", 100), ("status", "Status", 90)], 8)
        self.records_tree.pack(fill="both", expand=True)
        self.records_tree.bind("<<TreeviewSelect>>", lambda _: self.show_detail())
        self.refresh_records()

    def refresh_records(self):
        self.records_tree.delete(*self.records_tree.get_children())
        query, chosen = self.search_var.get().strip().lower(), self.filter_var.get()
        self.items = {str(i["item_id"]): i for i in self.db.get_items()}
        for iid, i in self.items.items():
            kind = i["report_type"].title()
            text = " ".join(str(i[k]) for k in ["item_id", "report_type", "title", "category",
                                                "description", "location", "status"]).lower()
            if query not in text or chosen not in ("All", kind, i["status"]):
                continue
            tag = "Recovered" if i["status"] == "Recovered" else kind
            self.records_tree.insert("", "end", iid=iid, tags=(tag,), values=(
                iid, kind, i["title"], i["category"], i["location"], i["report_date"], i["status"]))
        self.show_detail()

    def show_detail(self):
        selected = self.records_tree.selection()
        if not selected:
            self.detail_image.config(image="", text="")
            self.detail_text.config(text="No record selected")
            return
        i = self.items[selected[0]]
        thumb = self.photo(i["image_path"], (150, 105))
        self.detail_image.config(image=thumb or "", text="" if thumb else "No picture")
        self.detail_text.config(text=f"{i['title']}\n{i['description']}\n"
                                     f"Contact: {i['contact_name']}, {i['contact_info']}")

    def selected_id(self, tree):
        if not tree.selection():
            messagebox.showwarning("Select a record", "Please select a record first.")
            return None
        return int(tree.selection()[0])

    def mark_recovered(self):
        item_id = self.selected_id(self.records_tree)
        if item_id is not None:
            self.db.update_status(item_id, "Recovered")
            self.refresh_all()
            messagebox.showinfo("Updated", "Record marked as recovered.")

    def delete_selected(self):
        item_id = self.selected_id(self.records_tree)
        if item_id is not None and messagebox.askyesno(
                "Confirm deletion", "Permanently delete this item record?"):
            self.db.delete_item(item_id)
            self.refresh_all()

    # ---------- Matching ----------
    def build_matches(self, page):
        self.heading(page, "AI matching",
                     "Suggestions only. An administrator must confirm that the items are the same.")
        top = tk.Frame(page, bg=PAPER)
        top.pack(fill="x", pady=(0, 10))
        button(top, "Run matching", self.run_matching).pack(side="left")
        if self.user["role"] == "admin":
            button(top, "Verify selected match", self.verify_selected, FOUND, WHITE, INK2).pack(
                side="left", padx=10)
        self.compare = tk.Frame(page, bg=PAPER, height=230)
        self.compare.pack(side="bottom", fill="x", pady=(12, 0))
        self.compare.pack_propagate(False)
        self.matches_tree = self.tree(page, [
            ("lost", "Lost item", 160), ("found", "Found item", 160), ("description", "Text %", 75),
            ("category", "Category %", 90), ("location", "Location %", 90), ("date", "Date %", 75),
            ("score", "Overall %", 85), ("verified", "Verified", 75)], 7)
        self.matches_tree.pack(fill="both", expand=True)
        self.matches_tree.bind("<<TreeviewSelect>>", lambda _: self.show_comparison())
        self.refresh_matches()

    def run_matching(self):
        lost, found = self.db.get_items("lost", "Open"), self.db.get_items("found", "Open")
        results = find_matches(lost, found, threshold=20)
        for r in results:
            self.db.save_match(r["lost"]["item_id"], r["found"]["item_id"], r["score"])
        self.refresh_matches()
        self.refresh_dashboard()
        messagebox.showinfo("Matching complete",
                            f"Compared {len(lost)} lost and {len(found)} found reports.\n"
                            f"Potential candidates: {len(results)}")

    def refresh_matches(self):
        self.matches_tree.delete(*self.matches_tree.get_children())
        items = {i["item_id"]: i for i in self.db.get_items()}
        self.match_data = {}
        for m in self.db.get_matches():
            lost, found = items[m["lost_item_id"]], items[m["found_item_id"]]
            parts = calculate_match(lost, found)
            iid = str(m["match_id"])
            self.match_data[iid] = (lost, found, m["score"])
            self.matches_tree.insert("", "end", iid=iid, values=(
                lost["title"], found["title"], f"{parts['description']:.0f}",
                f"{parts['category']:.0f}", f"{parts['location']:.0f}", f"{parts['date']:.0f}",
                f"{m['score']:.1f}", "Yes" if m["verified"] else "No"))
        children = self.matches_tree.get_children()
        if children:
            self.matches_tree.selection_set(children[0])
        self.show_comparison()

    def show_comparison(self):
        for w in self.compare.winfo_children():
            w.destroy()
        selected = self.matches_tree.selection()
        if not selected:
            label(self.compare, "No matches yet. Select Run matching to compare reports.",
                  fg=MUTED).pack(pady=40)
            return
        lost, found, score = self.match_data[selected[0]]
        middle = draw_tag(self.compare, 190, 120, PAPER)
        middle.create_text(108, 48, text=f"{score:.0f}%", fill=INK, font=font(28, True))
        middle.create_text(108, 88, text="match score", fill=INK, font=font(10))
        for n, (item, color, title) in enumerate([(lost, LOST, "Lost"), (found, FOUND, "Found")]):
            box = card(self.compare)
            box.place(relx=0 if n == 0 else 1, x=0, anchor="nw" if n == 0 else "ne",
                      relwidth=.36, relheight=1)
            tk.Frame(box, bg=color, height=5).pack(fill="x")
            label(box, f"{title}: {item['title']}", 12, True, color).pack(pady=(6, 4))
            thumb = self.photo(item["image_path"], (200, 115))
            label(box, "" if thumb else "No picture", fg=MUTED, image=thumb or "").pack()
            label(box, f"{item['location']}, {item['report_date']}", 9, fg=MUTED,
                  wraplength=260).pack(pady=4)
        middle.place(relx=.5, rely=.5, anchor="center")

    def verify_selected(self):
        match_id = self.selected_id(self.matches_tree)
        if match_id is not None and messagebox.askyesno(
                "Verify match",
                "Have you independently confirmed that these reports are the same item?"):
            self.db.verify_match(match_id)
            self.refresh_all()
            messagebox.showinfo("Verified", "Both records are marked recovered.")

    # ---------- Analytics ----------
    def build_analytics(self, page):
        self.heading(page, "Analytics", "Calculated from the current item records.")
        self.summary = label(page, "", 11, justify="left")
        self.summary.pack(anchor="w", pady=(0, 10))
        self.chart_frame = card(page, padx=10, pady=10)
        self.chart_frame.pack(fill="both", expand=True)

    def refresh_analytics(self):
        s = summarize(self.db.get_items())
        self.summary.config(text=(
            f"Recovery rate: {s['recovery_rate']}%      Top category: {s['top_category']}\n"
            f"Top location: {s['top_location']}      "
            f"Average reports per category: {s.get('average_category_reports', 0)}"))
        for w in self.chart_frame.winfo_children():
            w.destroy()
        try:
            from matplotlib.figure import Figure
            from matplotlib.ticker import MaxNLocator
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            fig = Figure(figsize=(8, 4), dpi=100, facecolor=WHITE, layout="constrained")
            for n, (key, title, color) in enumerate([
                    ("categories", "Reports by category", INK2),
                    ("locations", "Top campus locations", "#d59a1c")]):
                ax = fig.add_subplot(1, 2, n + 1)
                series = s[key].head(6)[::-1]
                if len(series):
                    bars = ax.barh([str(x)[:20] for x in series.index], series.values, color=color)
                    ax.bar_label(bars, padding=3)
                    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
                ax.set_title(title, color=INK, fontweight="bold", loc="left")
                ax.spines[["top", "right"]].set_visible(False)
            canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
        except Exception as exc:
            label(self.chart_frame, f"Charts unavailable: {exc}\nInstall requirements.txt.",
                  fg=LOST).pack()

    # ---------- Shared actions ----------
    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv",
                                            filetypes=[("CSV files", "*.csv")],
                                            initialfile="campustrace_items.csv")
        if not path:
            return
        items = self.db.export_items()
        if not items:
            messagebox.showinfo("No records", "There are no records to export.")
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=list(items[0].keys()))
                writer.writeheader()
                writer.writerows(items)
            messagebox.showinfo("Export complete", f"Exported {len(items)} records.")
        except OSError as exc:
            messagebox.showerror("Export failed", str(exc))

    def load_demo(self):
        added = add_sample_data(self.db)
        self.refresh_all()
        messagebox.showinfo("Demo data", "Sample records added." if added
                            else "Records already exist; demo data was not duplicated.")

    def refresh_all(self):
        self.refresh_dashboard()
        self.refresh_records()
        self.refresh_matches()
        self.refresh_analytics()


def launch():
    root = tk.Tk()
    CampusTraceApp(root)
    root.mainloop()
