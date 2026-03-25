import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import json
import os
from datetime import datetime

DATA_FILE = "inventory.json"


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return []


def save_data(inventory):
    with open(DATA_FILE, "w") as f:
        json.dump(inventory, f, indent=2)


class InventoryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Inventory Tracking System")
        self.root.geometry("950x600")
        self.root.configure(bg="#f0f2f5")

        self.inventory = load_data()
        self.filtered = list(self.inventory)

        self._build_header()
        self._build_toolbar()
        self._build_table()
        self._build_status_bar()

        self.refresh_table()

    # ── Header ──────────────────────────────────────────────────────────────
    def _build_header(self):
        header = tk.Frame(self.root, bg="#2c3e50", height=55)
        header.pack(fill="x")
        tk.Label(
            header,
            text="📦  Inventory Tracking System",
            bg="#2c3e50",
            fg="white",
            font=("Helvetica", 16, "bold"),
        ).pack(side="left", padx=20, pady=12)

    # ── Toolbar ─────────────────────────────────────────────────────────────
    def _build_toolbar(self):
        bar = tk.Frame(self.root, bg="#f0f2f5", pady=8)
        bar.pack(fill="x", padx=16)

        # Search
        tk.Label(bar, text="Search:", bg="#f0f2f5", font=("Helvetica", 10)).pack(
            side="left"
        )
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *_: self.apply_search())
        search_entry = tk.Entry(
            bar, textvariable=self.search_var, width=28, font=("Helvetica", 10)
        )
        search_entry.pack(side="left", padx=(4, 20))

        # Category filter
        tk.Label(bar, text="Category:", bg="#f0f2f5", font=("Helvetica", 10)).pack(
            side="left"
        )
        self.cat_var = tk.StringVar(value="All")
        self.cat_combo = ttk.Combobox(
            bar, textvariable=self.cat_var, width=14, state="readonly"
        )
        self.cat_combo.pack(side="left", padx=(4, 20))
        self.cat_combo.bind("<<ComboboxSelected>>", lambda _: self.apply_search())

        # Buttons
        btn_cfg = dict(font=("Helvetica", 9, "bold"), relief="flat", cursor="hand2", padx=10, pady=5)
        tk.Button(bar, text="＋  Add Item", bg="#27ae60", fg="white",
                  command=self.open_add_dialog, **btn_cfg).pack(side="left", padx=4)
        tk.Button(bar, text="✏  Edit", bg="#2980b9", fg="white",
                  command=self.open_edit_dialog, **btn_cfg).pack(side="left", padx=4)
        tk.Button(bar, text="🗑  Delete", bg="#e74c3c", fg="white",
                  command=self.delete_item, **btn_cfg).pack(side="left", padx=4)
        tk.Button(bar, text="📤  Export CSV", bg="#8e44ad", fg="white",
                  command=self.export_csv, **btn_cfg).pack(side="right", padx=4)

    # ── Table ────────────────────────────────────────────────────────────────
    def _build_table(self):
        frame = tk.Frame(self.root, bg="#f0f2f5")
        frame.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        cols = ("ID", "Name", "Category", "Quantity", "Unit", "Price (KES)", "Low Stock Alert", "Last Updated")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", selectmode="browse")

        col_widths = [50, 180, 110, 80, 70, 110, 120, 140]
        for col, w in zip(cols, col_widths):
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_by(c))
            self.tree.column(col, width=w, anchor="center")

        # Style
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", rowheight=26, font=("Helvetica", 9))
        style.configure("Treeview.Heading", font=("Helvetica", 9, "bold"), background="#2c3e50", foreground="white")
        style.map("Treeview", background=[("selected", "#3498db")])

        self.tree.tag_configure("low", background="#fde8e8")
        self.tree.tag_configure("ok", background="#ffffff")
        self.tree.tag_configure("alt", background="#f7f9fc")

        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", lambda _: self.open_edit_dialog())

    # ── Status Bar ───────────────────────────────────────────────────────────
    def _build_status_bar(self):
        self.status_var = tk.StringVar()
        tk.Label(
            self.root,
            textvariable=self.status_var,
            bg="#2c3e50",
            fg="white",
            font=("Helvetica", 9),
            anchor="w",
            padx=10,
        ).pack(fill="x", side="bottom")

    # ── Data helpers ─────────────────────────────────────────────────────────
    def next_id(self):
        return max((item["id"] for item in self.inventory), default=0) + 1

    def update_category_filter(self):
        cats = sorted(set(i["category"] for i in self.inventory))
        self.cat_combo["values"] = ["All"] + cats
        if self.cat_var.get() not in ["All"] + cats:
            self.cat_var.set("All")

    def apply_search(self):
        q = self.search_var.get().lower()
        cat = self.cat_var.get()
        self.filtered = [
            i for i in self.inventory
            if (q in i["name"].lower() or q in i["category"].lower())
            and (cat == "All" or i["category"] == cat)
        ]
        self.refresh_table()

    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for idx, item in enumerate(self.filtered):
            low = item["quantity"] <= item.get("alert", 0)
            tag = "low" if low else ("alt" if idx % 2 else "ok")
            self.tree.insert(
                "",
                "end",
                iid=str(item["id"]),
                values=(
                    item["id"],
                    item["name"],
                    item["category"],
                    item["quantity"],
                    item.get("unit", "pcs"),
                    f"{item.get('price', 0):,.2f}",
                    item.get("alert", 0),
                    item.get("updated", "—"),
                ),
                tags=(tag,),
            )
        low_count = sum(1 for i in self.inventory if i["quantity"] <= i.get("alert", 0))
        self.status_var.set(
            f"  {len(self.filtered)} item(s) shown  |  Total items: {len(self.inventory)}"
            + (f"  |  ⚠ {low_count} low-stock alert(s)" if low_count else "")
        )
        self.update_category_filter()

    def sort_by(self, col):
        col_map = {
            "ID": "id", "Name": "name", "Category": "category",
            "Quantity": "quantity", "Price (KES)": "price",
        }
        key = col_map.get(col, col.lower())
        self.filtered.sort(key=lambda x: x.get(key, ""))
        self.refresh_table()

    # ── Add / Edit Dialog ────────────────────────────────────────────────────
    def _item_dialog(self, title, item=None):
        dlg = tk.Toplevel(self.root)
        dlg.title(title)
        dlg.geometry("380x340")
        dlg.resizable(False, False)
        dlg.configure(bg="#f0f2f5")
        dlg.grab_set()

        fields = [
            ("Name *", "name", ""),
            ("Category *", "category", ""),
            ("Quantity *", "quantity", "0"),
            ("Unit", "unit", "pcs"),
            ("Price (KES)", "price", "0"),
            ("Low Stock Alert", "alert", "5"),
        ]

        entries = {}
        for row, (label, key, default) in enumerate(fields):
            tk.Label(dlg, text=label, bg="#f0f2f5", font=("Helvetica", 10), anchor="w", width=18).grid(
                row=row, column=0, padx=16, pady=6, sticky="w"
            )
            var = tk.StringVar(value=item.get(key, default) if item else default)
            e = tk.Entry(dlg, textvariable=var, font=("Helvetica", 10), width=22)
            e.grid(row=row, column=1, padx=8, pady=6)
            entries[key] = var

        result = {}

        def on_save():
            name = entries["name"].get().strip()
            category = entries["category"].get().strip()
            if not name or not category:
                messagebox.showwarning("Validation", "Name and Category are required.", parent=dlg)
                return
            try:
                qty = int(entries["quantity"].get())
                price = float(entries["price"].get())
                alert = int(entries["alert"].get())
            except ValueError:
                messagebox.showwarning("Validation", "Quantity and Alert must be integers; Price a number.", parent=dlg)
                return
            result.update({
                "name": name, "category": category, "quantity": qty,
                "unit": entries["unit"].get().strip() or "pcs",
                "price": price, "alert": alert,
                "updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
            })
            dlg.destroy()

        btn_frame = tk.Frame(dlg, bg="#f0f2f5")
        btn_frame.grid(row=len(fields), column=0, columnspan=2, pady=12)
        tk.Button(btn_frame, text="Save", bg="#27ae60", fg="white", font=("Helvetica", 10, "bold"),
                  relief="flat", padx=20, pady=6, command=on_save).pack(side="left", padx=8)
        tk.Button(btn_frame, text="Cancel", bg="#95a5a6", fg="white", font=("Helvetica", 10),
                  relief="flat", padx=20, pady=6, command=dlg.destroy).pack(side="left", padx=8)

        self.root.wait_window(dlg)
        return result if result else None

    def open_add_dialog(self):
        data = self._item_dialog("Add New Item")
        if data:
            data["id"] = self.next_id()
            self.inventory.append(data)
            save_data(self.inventory)
            self.apply_search()

    def open_edit_dialog(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Edit", "Please select an item to edit.")
            return
        item_id = int(sel[0])
        item = next((i for i in self.inventory if i["id"] == item_id), None)
        if not item:
            return
        data = self._item_dialog("Edit Item", item)
        if data:
            item.update(data)
            save_data(self.inventory)
            self.apply_search()

    def delete_item(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Delete", "Please select an item to delete.")
            return
        item_id = int(sel[0])
        item = next((i for i in self.inventory if i["id"] == item_id), None)
        if not item:
            return
        if messagebox.askyesno("Confirm Delete", f"Delete '{item['name']}'?"):
            self.inventory = [i for i in self.inventory if i["id"] != item_id]
            save_data(self.inventory)
            self.apply_search()

    # ── Export CSV ───────────────────────────────────────────────────────────
    def export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"inventory_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        )
        if not path:
            return
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(
                f, fieldnames=["id", "name", "category", "quantity", "unit", "price", "alert", "updated"]
            )
            writer.writeheader()
            writer.writerows(self.filtered)
        messagebox.showinfo("Export", f"Exported {len(self.filtered)} item(s) to:\n{path}")


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = InventoryApp(root)
    root.mainloop()