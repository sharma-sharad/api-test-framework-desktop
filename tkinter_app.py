from __future__ import annotations

import json
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import pandas as pd

from src.api_tester.auth import authenticate
from src.api_tester.comparison import compare_api_results
from src.api_tester.execution import ExecutionConfig, execute_sheets
from src.api_tester.logging_config import AUDIT_FILE, LOG_FILE, setup_logging
from src.api_tester.reports import build_report_workbook, summarize_report
from src.api_tester.templates import build_template_workbook, read_selected_sheets, supported_sheets


LOGGER = setup_logging()


class ApiTestDesktopApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("API Regression Testing Framework")
        self.geometry("1180x760")
        self.minsize(980, 640)

        self.session_id = tk.StringVar()
        self.uploaded_file: str | None = None
        self.report_df = pd.DataFrame()
        self.sheet_vars = {sheet: tk.BooleanVar(value=True) for sheet in supported_sheets()}

        self._build_ui()

    def _build_ui(self) -> None:
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.auth_tab = ttk.Frame(notebook)
        self.template_tab = ttk.Frame(notebook)
        self.execution_tab = ttk.Frame(notebook)
        self.lab_tab = ttk.Frame(notebook)
        self.logs_tab = ttk.Frame(notebook)

        notebook.add(self.auth_tab, text="Authentication")
        notebook.add(self.template_tab, text="Template")
        notebook.add(self.execution_tab, text="Execute")
        notebook.add(self.lab_tab, text="Comparison Lab")
        notebook.add(self.logs_tab, text="Logs")

        self._build_auth_tab()
        self._build_template_tab()
        self._build_execution_tab()
        self._build_lab_tab()
        self._build_logs_tab()

    def _build_auth_tab(self) -> None:
        frame = ttk.LabelFrame(self.auth_tab, text="Step 1: Authentication")
        frame.pack(fill=tk.X, padx=14, pady=14)

        self.auth_url = self._entry_row(frame, "AUTH URL", 0, width=90)
        self.username = self._entry_row(frame, "Username", 1, width=45)
        self.password = self._entry_row(frame, "Password", 2, width=45, show="*")

        self.auth_verify_ssl = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="Verify SSL certificates", variable=self.auth_verify_ssl).grid(
            row=3, column=1, sticky=tk.W, padx=8, pady=6
        )
        self.auth_ca_bundle = self._entry_row(frame, "Custom CA bundle path", 4, width=90)

        ttk.Button(frame, text="Authenticate", command=self.authenticate_user).grid(
            row=5, column=1, sticky=tk.W, padx=8, pady=10
        )

        session_frame = ttk.LabelFrame(self.auth_tab, text="Session")
        session_frame.pack(fill=tk.X, padx=14, pady=8)
        ttk.Label(session_frame, text="IDS-SESSION-ID").grid(row=0, column=0, sticky=tk.W, padx=8, pady=8)
        ttk.Entry(session_frame, textvariable=self.session_id, width=90, show="*").grid(
            row=0, column=1, sticky=tk.W, padx=8, pady=8
        )

    def _build_template_tab(self) -> None:
        frame = ttk.LabelFrame(self.template_tab, text="Step 2: Template Download")
        frame.pack(fill=tk.X, padx=14, pady=14)

        ttk.Label(frame, text="Select sheets").grid(row=0, column=0, sticky=tk.W, padx=8, pady=8)
        for index, sheet in enumerate(supported_sheets(), start=1):
            ttk.Checkbutton(frame, text=sheet, variable=self.sheet_vars[sheet]).grid(
                row=index, column=1, sticky=tk.W, padx=8, pady=3
            )
        ttk.Button(frame, text="Save Excel Template", command=self.save_template).grid(
            row=len(supported_sheets()) + 1, column=1, sticky=tk.W, padx=8, pady=12
        )

    def _build_execution_tab(self) -> None:
        top = ttk.LabelFrame(self.execution_tab, text="Step 3 and 4: Upload and Execute")
        top.pack(fill=tk.X, padx=14, pady=14)

        ttk.Button(top, text="Choose Test Case Excel", command=self.choose_excel).grid(
            row=0, column=0, sticky=tk.W, padx=8, pady=8
        )
        self.upload_label = ttk.Label(top, text="No file selected")
        self.upload_label.grid(row=0, column=1, sticky=tk.W, padx=8, pady=8)

        self.execute_all_supported = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            top,
            text="Execute all supported sheets found in workbook",
            variable=self.execute_all_supported,
        ).grid(row=1, column=1, sticky=tk.W, padx=8, pady=4)

        ttk.Label(top, text="Timeout seconds").grid(row=2, column=0, sticky=tk.W, padx=8, pady=6)
        self.timeout = tk.IntVar(value=60)
        ttk.Spinbox(top, from_=1, to=300, textvariable=self.timeout, width=8).grid(
            row=2, column=1, sticky=tk.W, padx=8, pady=6
        )

        ttk.Label(top, text="Parallel workers").grid(row=3, column=0, sticky=tk.W, padx=8, pady=6)
        self.max_workers = tk.IntVar(value=5)
        ttk.Spinbox(top, from_=1, to=50, textvariable=self.max_workers, width=8).grid(
            row=3, column=1, sticky=tk.W, padx=8, pady=6
        )

        self.ignore_order = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="Ignore array order in response comparison", variable=self.ignore_order).grid(
            row=4, column=1, sticky=tk.W, padx=8, pady=4
        )

        self.exec_verify_ssl = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text="Verify SSL certificates", variable=self.exec_verify_ssl).grid(
            row=5, column=1, sticky=tk.W, padx=8, pady=4
        )
        self.exec_ca_bundle = self._entry_row(top, "Custom CA bundle path", 6, width=80)

        ttk.Button(top, text="Execute Test Cases", command=self.execute_testcases).grid(
            row=7, column=1, sticky=tk.W, padx=8, pady=12
        )
        ttk.Button(top, text="Save Validation Report", command=self.save_report).grid(
            row=7, column=1, sticky=tk.W, padx=160, pady=12
        )

        summary = ttk.LabelFrame(self.execution_tab, text="Summary")
        summary.pack(fill=tk.X, padx=14, pady=4)
        self.summary_text = tk.StringVar(value="No execution yet.")
        ttk.Label(summary, textvariable=self.summary_text).pack(anchor=tk.W, padx=8, pady=8)

        table_frame = ttk.Frame(self.execution_tab)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=10)
        columns = (
            "SheetName",
            "TestcaseNumber",
            "overall_pass",
            "status_match",
            "response_match",
            "performance_match",
            "differences_summary",
        )
        self.report_tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        for column in columns:
            self.report_tree.heading(column, text=column)
            self.report_tree.column(column, width=150 if column != "differences_summary" else 440)
        yscroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.report_tree.yview)
        self.report_tree.configure(yscrollcommand=yscroll.set)
        self.report_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        yscroll.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_lab_tab(self) -> None:
        frame = ttk.LabelFrame(self.lab_tab, text="Comparison Lab")
        frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)

        left = ttk.Frame(frame)
        right = ttk.Frame(frame)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8, pady=8)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=8, pady=8)

        ttk.Label(left, text="Old status").pack(anchor=tk.W)
        self.lab_old_status = tk.IntVar(value=200)
        ttk.Spinbox(left, from_=100, to=599, textvariable=self.lab_old_status, width=8).pack(anchor=tk.W)
        ttk.Label(left, text="Old response body").pack(anchor=tk.W, pady=(8, 0))
        self.lab_old_body = tk.Text(left, height=18)
        self.lab_old_body.pack(fill=tk.BOTH, expand=True)
        self.lab_old_body.insert(tk.END, json.dumps({"claimId": 101, "status": "OPEN"}, indent=2))

        ttk.Label(right, text="New status").pack(anchor=tk.W)
        self.lab_new_status = tk.IntVar(value=200)
        ttk.Spinbox(right, from_=100, to=599, textvariable=self.lab_new_status, width=8).pack(anchor=tk.W)
        ttk.Label(right, text="New response body").pack(anchor=tk.W, pady=(8, 0))
        self.lab_new_body = tk.Text(right, height=18)
        self.lab_new_body.pack(fill=tk.BOTH, expand=True)
        self.lab_new_body.insert(tk.END, json.dumps({"claimId": 101, "status": "CLOSED"}, indent=2))

        bottom = ttk.Frame(self.lab_tab)
        bottom.pack(fill=tk.BOTH, expand=True, padx=14, pady=8)
        ttk.Button(bottom, text="Compare Sample Responses", command=self.compare_lab).pack(anchor=tk.W)
        self.lab_output = tk.Text(bottom, height=10)
        self.lab_output.pack(fill=tk.BOTH, expand=True, pady=8)

    def _build_logs_tab(self) -> None:
        frame = ttk.Frame(self.logs_tab)
        frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)
        ttk.Button(frame, text="Refresh Logs", command=self.refresh_logs).pack(anchor=tk.W)
        self.logs_output = tk.Text(frame)
        self.logs_output.pack(fill=tk.BOTH, expand=True, pady=8)

    def _entry_row(self, parent: ttk.Frame, label: str, row: int, width: int = 40, show: str | None = None) -> ttk.Entry:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W, padx=8, pady=6)
        entry = ttk.Entry(parent, width=width, show=show)
        entry.grid(row=row, column=1, sticky=tk.W, padx=8, pady=6)
        return entry

    def selected_sheets(self) -> list[str]:
        return [sheet for sheet, variable in self.sheet_vars.items() if variable.get()]

    def authenticate_user(self) -> None:
        def worker() -> None:
            try:
                session_id = authenticate(
                    self.auth_url.get(),
                    self.username.get(),
                    self.password.get(),
                    verify_ssl=self.auth_verify_ssl.get(),
                    ca_bundle_path=self.auth_ca_bundle.get(),
                )
                self.after(0, lambda: self.session_id.set(session_id))
                self.after(0, lambda: messagebox.showinfo("Authentication", "Authentication successful."))
            except Exception as exc:
                LOGGER.exception("Authentication failed")
                self.after(0, lambda: messagebox.showerror("Authentication failed", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def save_template(self) -> None:
        sheets = self.selected_sheets()
        if not sheets:
            messagebox.showwarning("Template", "Select at least one sheet.")
            return
        destination = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel workbook", "*.xlsx")],
            initialfile="api_testcase_template.xlsx",
        )
        if not destination:
            return
        workbook = build_template_workbook(sheets)
        Path(destination).write_bytes(workbook.getvalue())
        messagebox.showinfo("Template", f"Template saved to {destination}")

    def choose_excel(self) -> None:
        selected = filedialog.askopenfilename(filetypes=[("Excel workbook", "*.xlsx")])
        if selected:
            self.uploaded_file = selected
            self.upload_label.configure(text=selected)

    def execute_testcases(self) -> None:
        if not self.uploaded_file:
            messagebox.showwarning("Execution", "Choose an Excel file first.")
            return
        if not self.session_id.get():
            messagebox.showwarning("Execution", "Authenticate or paste a session ID first.")
            return

        def worker() -> None:
            try:
                workbook = pd.ExcelFile(self.uploaded_file)
                if self.execute_all_supported.get():
                    sheets = [sheet for sheet in supported_sheets() if sheet in workbook.sheet_names]
                else:
                    sheets = self.selected_sheets()
                if not sheets:
                    raise ValueError("No supported sheets selected or found in workbook.")
                dataframes = read_selected_sheets(self.uploaded_file, sheets)
                config = ExecutionConfig(
                    session_id=self.session_id.get(),
                    timeout=int(self.timeout.get()),
                    max_workers=int(self.max_workers.get()),
                    ignore_order=self.ignore_order.get(),
                    verify_ssl=self.exec_verify_ssl.get(),
                    ca_bundle_path=self.exec_ca_bundle.get(),
                )
                report_df = execute_sheets(dataframes, config)
                self.after(0, lambda: self.show_report(report_df))
            except Exception as exc:
                LOGGER.exception("Execution failed")
                self.after(0, lambda: messagebox.showerror("Execution failed", str(exc)))

        self.summary_text.set("Execution running...")
        threading.Thread(target=worker, daemon=True).start()

    def show_report(self, report_df: pd.DataFrame) -> None:
        self.report_df = report_df
        summary = summarize_report(report_df)
        self.summary_text.set(
            "Total: {total} | Passed: {passed} | Failed: {failed} | "
            "Status mismatches: {status_mismatches} | Response mismatches: {response_mismatches} | "
            "Performance passed: {performance_passed} | Performance failed: {performance_failed}".format(**summary)
        )
        self.report_tree.delete(*self.report_tree.get_children())
        for _, row in report_df.iterrows():
            self.report_tree.insert(
                "",
                tk.END,
                values=(
                    row.get("SheetName", ""),
                    row.get("TestcaseNumber", ""),
                    row.get("overall_pass", ""),
                    row.get("status_match", ""),
                    row.get("response_match", ""),
                    row.get("performance_match", ""),
                    str(row.get("differences_summary", ""))[:500],
                ),
            )

    def save_report(self) -> None:
        if self.report_df.empty:
            messagebox.showwarning("Report", "Run execution before saving a report.")
            return
        destination = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel workbook", "*.xlsx")],
            initialfile="api_validation_report.xlsx",
        )
        if not destination:
            return
        report = build_report_workbook(self.report_df)
        Path(destination).write_bytes(report.getvalue())
        messagebox.showinfo("Report", f"Report saved to {destination}")

    def compare_lab(self) -> None:
        result = compare_api_results(
            {
                "status_code": self.lab_old_status.get(),
                "response_text": self.lab_old_body.get("1.0", tk.END),
                "elapsed_ms": 100,
            },
            {
                "status_code": self.lab_new_status.get(),
                "response_text": self.lab_new_body.get("1.0", tk.END),
                "elapsed_ms": 100,
            },
        )
        self.lab_output.delete("1.0", tk.END)
        self.lab_output.insert(tk.END, result["differences_summary"])
        self.lab_output.insert(tk.END, "\n\nRaw result:\n")
        self.lab_output.insert(tk.END, json.dumps(result, indent=2, default=str))

    def refresh_logs(self) -> None:
        self.logs_output.delete("1.0", tk.END)
        for label, path in (("Application Log", LOG_FILE), ("Audit Trail", AUDIT_FILE)):
            self.logs_output.insert(tk.END, f"===== {label}: {path} =====\n")
            if path.exists():
                self.logs_output.insert(tk.END, path.read_text(encoding="utf-8")[-12000:])
            else:
                self.logs_output.insert(tk.END, "No log file found yet.\n")
            self.logs_output.insert(tk.END, "\n\n")


if __name__ == "__main__":
    app = ApiTestDesktopApp()
    app.mainloop()
