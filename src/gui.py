# src/gui.py
import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import threading
import concurrent.futures
import queue
from pathlib import Path
from typing import List, Dict, Any
import shutil
import json
import os

from src.utils import setup_logging, log_queue
from src.converters import get_converter
from src.compressors import get_compressor

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

SETTINGS_FILE = Path("settings.json")

class InputListFrame(ctk.CTkFrame):
    """Reusable component for managing a list of input files/folders."""
    def __init__(self, master, title="Source Inputs"):
        super().__init__(master, fg_color="transparent")
        
        self.input_rows: List[Dict[str, Any]] = []
        self._row_counter = 0
        
        # Ensure title and buttons spread apart
        self.grid_columnconfigure(0, weight=1)

        # Header
        self.lbl_title = ctk.CTkLabel(self, text=title, font=("Arial", 14, "bold"))
        self.lbl_title.grid(row=0, column=0, sticky="w", pady=(0, 5))
        
        # Add Buttons Frame
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.grid(row=0, column=1, sticky="e", pady=(0, 5))
        
        self.btn_add_folder = ctk.CTkButton(self.btn_frame, text="+ Add Folder", width=100, command=self.add_folder)
        self.btn_add_folder.pack(side="left", padx=5)
        
        self.btn_add_files = ctk.CTkButton(self.btn_frame, text="+ Add File(s)", width=100, command=self.add_files)
        self.btn_add_files.pack(side="left", padx=5)
        
        # Scrollable List
        self.scroll = ctk.CTkScrollableFrame(self, height=180, label_text="Selected Items")
        self.scroll.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.scroll.grid_columnconfigure(1, weight=1)
        
    def add_folder(self):
        path = filedialog.askdirectory()
        if path:
            self._add_row("folder", path)

    def add_files(self):
        files = filedialog.askopenfilenames()
        if files:
            self._add_row("files", list(files))

    def _add_row(self, type_str, data):
        row_id = self._row_counter
        self._row_counter += 1
        
        frame = ctk.CTkFrame(self.scroll)
        frame.pack(fill="x", padx=5, pady=2)
        frame.grid_columnconfigure(1, weight=1)

        type_text = "[FOLDER]" if type_str == "folder" else "[FILES]"
        ctk.CTkLabel(frame, text=type_text, width=60, text_color="gray").grid(row=0, column=0, padx=5)

        display_text = str(data) if type_str == "folder" else (f"{len(data)} files" if len(data) > 1 else Path(data[0]).name)
        ctk.CTkLabel(frame, text=display_text, anchor="w").grid(row=0, column=1, sticky="ew", padx=5)

        # Recursive check for folders
        rec_var = None
        if type_str == "folder":
            rec_var = tk.BooleanVar(value=False)
            ctk.CTkCheckBox(frame, text="Recursive", variable=rec_var, width=80).grid(row=0, column=2, padx=5)

        ctk.CTkButton(frame, text="X", width=30, fg_color="red", command=lambda: self._remove_row(row_id)).grid(row=0, column=3, padx=5)

        self.input_rows.append({
            'id': row_id, 'type': type_str, 'path': data, 'recursive_var': rec_var, 'frame': frame
        })

    def _remove_row(self, row_id):
        for i, row in enumerate(self.input_rows):
            if row['id'] == row_id:
                row['frame'].destroy()
                self.input_rows.pop(i)
                break
    
    def get_all_files(self, logger=None) -> List[Path]:
        all_files = set()
        for row in self.input_rows:
            try:
                if row['type'] == "folder":
                    src = Path(row['path'])
                    recur = row['recursive_var'].get() if row['recursive_var'] else False
                    if src.exists():
                        gen = src.rglob('*') if recur else src.iterdir()
                        for f in gen:
                            if f.is_file(): all_files.add(f)
                else:
                    for p in row['path']:
                        pf = Path(p)
                        if pf.exists() and pf.is_file(): all_files.add(pf)
            except Exception as e:
                if logger: logger.error(f"Error gathering files: {e}")
        return list(all_files)


class OmniConvertApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("OmniConvert - Professional File Converter")
        self.geometry("900x800")
        self.logger = setup_logging()
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=0) # Log area

        self.last_generated_files: List[str] = [] # Store as strings for JSON serialization

        # --- Tabs ---
        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=0, column=0, sticky="nsew", padx=20, pady=10)
        
        self.tab_convert = self.tabview.add("Convert")
        self.tab_compress = self.tabview.add("Compress")
        
        self._setup_convert_tab()
        self._setup_compress_tab()

        # --- Log Area (Shared) ---
        self.textbox_log = ctk.CTkTextbox(self, height=150)
        self.textbox_log.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
        
        self.progressbar = ctk.CTkProgressBar(self)
        self.progressbar.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 20))
        self.progressbar.set(0)
        
        self._start_log_listener()
        self.is_running = False
        
        self.load_settings()

    def _setup_convert_tab(self):
        t = self.tab_convert
        t.grid_columnconfigure(0, weight=1)
        
        # Inputs
        self.convert_inputs = InputListFrame(t, "Conversion Inputs")
        self.convert_inputs.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        
        # Output
        fr_out = ctk.CTkFrame(t, fg_color="transparent")
        fr_out.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        ctk.CTkButton(fr_out, text="Browse", width=80, command=lambda: self._select_dir(self.convert_output_var)).pack(side="right", padx=(10, 0))
        ctk.CTkLabel(fr_out, text="Output Folder:").pack(side="left")
        self.convert_output_var = tk.StringVar()
        ctk.CTkEntry(fr_out, textvariable=self.convert_output_var).pack(side="left", padx=10, fill="x", expand=True)

        # Settings
        fr_set = ctk.CTkFrame(t, fg_color="transparent")
        fr_set.grid(row=2, column=0, sticky="ew", padx=10, pady=10)
        
        ctk.CTkLabel(fr_set, text="Mode:").pack(side="left")
        self.convert_mode = tk.StringVar(value="All to PDF")
        self.combo_mode = ctk.CTkOptionMenu(fr_set, variable=self.convert_mode, 
            values=["All to PDF", "Docs to PDF", "Images to PDF", "PDF to Word", 
                    "PDF to Images", "Docs to Images", "Images to Image"],
            command=self._on_mode_change)
        self.combo_mode.pack(side="left", padx=10)
        
        self.fr_img_fmt = ctk.CTkFrame(fr_set, fg_color="transparent")
        ctk.CTkLabel(self.fr_img_fmt, text="Target Image Format:").pack(side="left")
        self.img_fmt_var = tk.StringVar(value="PNG")
        ctk.CTkOptionMenu(self.fr_img_fmt, variable=self.img_fmt_var, values=["PNG", "JPG", "WEBP", "BMP", "TIFF"], width=80).pack(side="left", padx=5)
        
        self.copy_unsupported_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(fr_set, text="Copy unsupported files", variable=self.copy_unsupported_var).pack(side="left", padx=20)
        
        # Start & Undo
        fr_act = ctk.CTkFrame(t, fg_color="transparent")
        fr_act.grid(row=3, column=0, pady=20)
        
        self.btn_convert_start = ctk.CTkButton(fr_act, text="Start Conversion", fg_color="green", command=self.start_conversion)
        self.btn_convert_start.pack(side="left", padx=10)
        
        ctk.CTkButton(fr_act, text="Delete Last Output", fg_color="red", width=120, command=self.delete_last_output).pack(side="left", padx=10)

    def _setup_compress_tab(self):
        t = self.tab_compress
        t.grid_columnconfigure(0, weight=1)
        
        self.compress_inputs = InputListFrame(t, "Files to Compress")
        self.compress_inputs.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        
        fr_out = ctk.CTkFrame(t, fg_color="transparent")
        fr_out.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        
        ctk.CTkButton(fr_out, text="Browse", width=80, command=lambda: self._select_dir(self.compress_output_var)).pack(side="right", padx=(10, 0))
        ctk.CTkLabel(fr_out, text="Output Folder:").pack(side="left")
        
        self.compress_output_var = tk.StringVar()
        ctk.CTkEntry(fr_out, textvariable=self.compress_output_var).pack(side="left", padx=10, fill="x", expand=True)
        
        fr_qual = ctk.CTkFrame(t, fg_color="transparent")
        fr_qual.grid(row=2, column=0, sticky="ew", padx=10, pady=10)
        ctk.CTkLabel(fr_qual, text="Compression Strength / Quality:").pack(side="left")
        self.quality_var = tk.IntVar(value=75)
        self.lbl_qual_val = ctk.CTkLabel(fr_qual, text="75")
        
        def update_qual_lbl(val):
            self.lbl_qual_val.configure(text=str(int(val)))
            
        self.slider_qual = ctk.CTkSlider(fr_qual, from_=10, to=95, variable=self.quality_var, command=update_qual_lbl)
        self.slider_qual.pack(side="left", padx=10, fill="x", expand=True)
        self.lbl_qual_val.pack(side="left", padx=5)
        
        fr_act = ctk.CTkFrame(t, fg_color="transparent")
        fr_act.grid(row=3, column=0, pady=20)
        
        self.btn_compress_start = ctk.CTkButton(fr_act, text="Start Compression", fg_color="blue", command=self.start_compression)
        self.btn_compress_start.pack(side="left", padx=10)
        
        ctk.CTkButton(fr_act, text="Delete Last Output", fg_color="red", width=120, command=self.delete_last_output).pack(side="left", padx=10)

    def _on_mode_change(self, mode):
        if mode in ["Docs to Images", "PDF to Images", "Images to Image"]:
            self.fr_img_fmt.pack(side="left", padx=20)
        else:
            self.fr_img_fmt.pack_forget()

    def _select_dir(self, var):
        d = filedialog.askdirectory()
        if d: 
            var.set(d)
            self.save_settings()

    def load_settings(self):
        if SETTINGS_FILE.exists():
            try:
                with open(SETTINGS_FILE, "r") as f:
                    data = json.load(f)
                    last_out = data.get("last_output_dir", "")
                    if last_out:
                        self.convert_output_var.set(last_out)
                        self.compress_output_var.set(last_out)
                    
                    self.last_generated_files = data.get("last_generated_files", [])
            except Exception as e:
                self.logger.error(f"Failed to load settings: {e}")

    def save_settings(self):
        try:
            out_dir = self.convert_output_var.get() or self.compress_output_var.get()
            data = {
                "last_output_dir": out_dir,
                "last_generated_files": self.last_generated_files
            }
            with open(SETTINGS_FILE, "w") as f:
                json.dump(data, f)
        except Exception as e:
            self.logger.error(f"Failed to save settings: {e}")

    def _start_log_listener(self):
        try:
            while True:
                record = log_queue.get_nowait()
                self.textbox_log.insert("end", record + "\n")
                self.textbox_log.see("end")
        except queue.Empty:
            pass
        finally:
            self.after(100, self._start_log_listener)

    def start_conversion(self):
        if self.is_running: return
        files = self.convert_inputs.get_all_files(self.logger)
        dst = self.convert_output_var.get()
        mode = self.convert_mode.get()
        if not files or not dst:
            messagebox.showwarning("Missing Info", "Please select inputs and output.")
            return
        self.save_settings()
        self.is_running = True
        self.btn_convert_start.configure(state="disabled")
        kwargs = {}
        if mode in ["Docs to Images", "PDF to Images", "Images to Image"]:
            kwargs['target_format'] = self.img_fmt_var.get()
        copy_unsupported = self.copy_unsupported_var.get()
        threading.Thread(target=self._run_process, args=(files, dst, "convert", mode, kwargs, copy_unsupported)).start()

    def start_compression(self):
        if self.is_running: return
        files = self.compress_inputs.get_all_files(self.logger)
        dst = self.compress_output_var.get()
        quality = self.quality_var.get()
        if not files or not dst:
            messagebox.showwarning("Missing Info", "Please select inputs and output.")
            return
        self.save_settings()
        self.is_running = True
        self.btn_compress_start.configure(state="disabled")
        threading.Thread(target=self._run_process, args=(files, dst, "compress", None, {'quality': quality}, False)).start()

    def delete_last_output(self):
        if not self.last_generated_files:
            messagebox.showinfo("Undo", "No 'last output' found to delete.")
            return
            
        missing = []
        to_delete = []
        for p_str in self.last_generated_files:
            path = Path(p_str)
            if path.exists():
                to_delete.append(path)
            else:
                missing.append(p_str)
        
        if missing:
            msg = "The following files are missing and cannot be deleted:\n" + "\n".join(missing[:10])
            if len(missing) > 10: msg += f"\n...and {len(missing)-10} more."
            messagebox.showwarning("Missing Files", msg)
            
        if not to_delete:
            if not missing:
                messagebox.showinfo("Wrapped Up", "Nothing to delete.")
            return

        confirm = messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete {len(to_delete)} files from the last run?")
        if confirm:
            count = 0
            for f in to_delete:
                try:
                    # Additional check
                    if f.exists():
                        os.remove(f)
                        count += 1
                except Exception as e:
                    self.logger.error(f"Failed to delete {f.name}: {e}")
            
            self.logger.info(f"Undo Action: Deleted {count} files.")
            messagebox.showinfo("Deleted", f"Successfully deleted {count} files.")
            self.last_generated_files = [] # Clear list
            self.save_settings() # Save empty state

    def _run_process(self, files, dst, action_type, mode, kwargs, copy_unsupported):
        dst_path = Path(dst)
        if not dst_path.exists(): dst_path.mkdir(parents=True, exist_ok=True)
        
        # Reset tracking list for this new run
        current_run_files = []
        
        total = len(files)
        processed = 0
        self.logger.info(f"Starting {action_type.title()} on {total} files...")

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            full_futures = {}
            for f in files:
                if action_type == "convert":
                    obj = get_converter(mode, f)
                    if obj:
                        fut = executor.submit(obj.convert, f, dst_path, **kwargs)
                        full_futures[fut] = f
                        
                    elif copy_unsupported:
                        fut = executor.submit(self._copy_file, f, dst_path)
                        full_futures[fut] = f
                    else:
                        self.logger.info(f"Skipped unsupported file: {f.name}")
                        processed += 1
                        
                else: # compress
                    obj = get_compressor(f)
                    if obj:
                        fut = executor.submit(obj.compress, f, dst_path, **kwargs)
                        full_futures[fut] = f
                    else:
                         self.logger.info(f"Skipped unsupported file: {f.name}")
                         processed += 1

            if not full_futures and processed < total:
                self.logger.warning("No applicable files found (others skipped).")
            elif not full_futures and processed == total:
                self.logger.info("All files skipped (unsupported).")

            for fut in concurrent.futures.as_completed(full_futures):
                try:
                    result = fut.result()
                    # Accumulate paths
                    if isinstance(result, list): # From converter/compressor
                        current_run_files.extend([str(p) for p in result])
                    elif isinstance(result, bool) and result is True:
                         pass 
                except Exception as e:
                    self.logger.error(f"Error: {e}")
                
                processed += 1
                self.after(0, lambda p=processed/total: self.progressbar.set(p))
            
            if total > 0:
                 self.after(0, lambda p=processed/total: self.progressbar.set(p))

        # self.logger.info(f"Process ended. Captured {len(current_run_files)} generated files.")
        
        # Update state on main thread to avoid thread-safety issues with Tkinter/Filesystem
        self.after(0, lambda: self._on_process_complete(current_run_files))

    def _on_process_complete(self, generated_files):
        self.last_generated_files = generated_files
        self.save_settings()
        
        self.logger.info("Task Complete & Settings Saved.")
        self.is_running = False
        self.btn_convert_start.configure(state="normal")
        self.btn_compress_start.configure(state="normal")
        messagebox.showinfo("Done", "Process Finished")

    def _copy_file(self, src: Path, dst_folder: Path):
        try:
            shutil.copy2(src, dst_folder)
            self.logger.info(f"Copied unsupported file: {src.name}")
            return [dst_folder / src.name]
        except Exception as e:
            self.logger.error(f"Failed to copy {src.name}: {e}")
            return []

if __name__ == "__main__":
    app = OmniConvertApp()
    app.mainloop()
