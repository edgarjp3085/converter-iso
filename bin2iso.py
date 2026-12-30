#!/usr/bin/env python3
"""
bin2iso - Converte imagens .bin/.cue para .iso

Uso (GUI):   python bin2iso.py
Uso (CLI):   python bin2iso.py jogo.cue [saida.iso]

Extrai os 2048 bytes de dados de cada setor da primeira faixa de dados.
Faixas de áudio não existem em ISO e são ignoradas.
"""
import os
import re
import sys

# modo -> (tamanho do setor no arquivo, offset onde começam os 2048 bytes de dados)
MODES = {
    "MODE1/2048": (2048, 0),
    "MODE1/2352": (2352, 16),
    "MODE2/2336": (2336, 8),
    "MODE2/2352": (2352, 24),
}
DATA_SIZE = 2048
AUDIO_SECTOR = 2352


def msf_to_frames(msf):
    m, s, f = (int(x) for x in msf.split(":"))
    return (m * 60 + s) * 75 + f


def parse_cue(cue_path):
    """Retorna lista de faixas: dict(file, number, mode, index0, index1)."""
    base = os.path.dirname(os.path.abspath(cue_path))
    tracks, current_file, track = [], None, None

    with open(cue_path, "r", encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            line = line.strip()
            m = re.match(r'FILE\s+(?:"(.+)"|(\S+))\s+\w+', line, re.I)
            if m:
                current_file = os.path.join(base, m.group(1) or m.group(2))
                continue
            m = re.match(r"TRACK\s+(\d+)\s+(\S+)", line, re.I)
            if m:
                track = {"file": current_file, "number": int(m.group(1)),
                         "mode": m.group(2).upper(), "index0": None, "index1": None}
                tracks.append(track)
                continue
            m = re.match(r"INDEX\s+(\d+)\s+(\d+:\d+:\d+)", line, re.I)
            if m and track is not None:
                key = "index0" if int(m.group(1)) == 0 else "index1"
                if key == "index1" or track["index0"] is None:
                    track[key] = msf_to_frames(m.group(2))
    return tracks


def sector_size(mode):
    return MODES[mode][0] if mode in MODES else AUDIO_SECTOR


def convert(cue_path, iso_path=None, progress=None):
    tracks = parse_cue(cue_path)
    if not tracks:
        raise ValueError("Nenhuma faixa encontrada no arquivo .cue")

    idx = next((i for i, t in enumerate(tracks) if t["mode"] in MODES), None)
    if idx is None:
        raise ValueError("Nenhuma faixa de dados encontrada (só áudio?)")

    t = tracks[idx]
    if not os.path.isfile(t["file"]):
        raise FileNotFoundError(f"Arquivo .bin não encontrado: {t['file']}")
    if t["index1"] is None:
        raise ValueError("Faixa sem INDEX 01 no .cue")

    ssize, offset = MODES[t["mode"]]
    start = t["index1"] * ssize
    file_size = os.path.getsize(t["file"])

    # fim = início da próxima faixa no mesmo arquivo, ou fim do arquivo
    end = file_size
    for nxt in tracks[idx + 1:]:
        if nxt["file"] == t["file"]:
            frame = nxt["index0"] if nxt["index0"] is not None else nxt["index1"]
            if frame is not None:
                end = min(end, frame * sector_size(nxt["mode"]))
            break

    total = (end - start) // ssize
    if total <= 0:
        raise ValueError("Faixa de dados vazia")

    if not iso_path:
        iso_path = os.path.splitext(cue_path)[0] + ".iso"

    with open(t["file"], "rb") as src, open(iso_path, "wb") as dst:
        src.seek(start)
        for n in range(total):
            sector = src.read(ssize)
            if len(sector) < ssize:
                break
            dst.write(sector[offset:offset + DATA_SIZE])
            if progress and (n % 2000 == 0 or n == total - 1):
                progress((n + 1) / total)

    return iso_path, total, t["mode"]


def run_gui():
    import threading
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("BIN/CUE → ISO")
    root.geometry("520x220")
    root.resizable(False, False)

    cue_var, iso_var, status = tk.StringVar(), tk.StringVar(), tk.StringVar(value="Pronto.")

    def pick_cue():
        p = filedialog.askopenfilename(filetypes=[("CUE", "*.cue")])
        if p:
            cue_var.set(p)
            iso_var.set(os.path.splitext(p)[0] + ".iso")

    def pick_iso():
        p = filedialog.asksaveasfilename(defaultextension=".iso", filetypes=[("ISO", "*.iso")])
        if p:
            iso_var.set(p)

    def set_progress(frac):
        root.after(0, lambda: bar.configure(value=frac * 100))

    def work():
        try:
            out, total, mode = convert(cue_var.get(), iso_var.get(), set_progress)
            root.after(0, lambda: (status.set(f"Concluído: {total} setores ({mode})"),
                                   messagebox.showinfo("Pronto", f"ISO criada:\n{out}")))
        except Exception as e:
            msg = f"{type(e).__name__}: {e}"
            root.after(0, lambda m=msg: (status.set("Erro."), messagebox.showerror("Erro", m)))
        finally:
            root.after(0, lambda: btn.configure(state="normal"))

    def start():
        if not cue_var.get() or not iso_var.get():
            messagebox.showwarning("Atenção", "Selecione o .cue e o destino da .iso")
            return
        btn.configure(state="disabled")
        bar.configure(value=0)
        status.set("Convertendo...")
        threading.Thread(target=work, daemon=True).start()

    pad = {"padx": 10, "pady": 6}
    tk.Label(root, text="Arquivo .cue:").grid(row=0, column=0, sticky="w", **pad)
    tk.Entry(root, textvariable=cue_var, width=44).grid(row=0, column=1, **pad)
    tk.Button(root, text="...", command=pick_cue).grid(row=0, column=2, **pad)
    tk.Label(root, text="Salvar .iso em:").grid(row=1, column=0, sticky="w", **pad)
    tk.Entry(root, textvariable=iso_var, width=44).grid(row=1, column=1, **pad)
    tk.Button(root, text="...", command=pick_iso).grid(row=1, column=2, **pad)
    btn = tk.Button(root, text="Converter", command=start, width=16)
    btn.grid(row=2, column=0, columnspan=3, pady=12)
    bar = ttk.Progressbar(root, length=490, maximum=100)
    bar.grid(row=3, column=0, columnspan=3, padx=10)
    tk.Label(root, textvariable=status).grid(row=4, column=0, columnspan=3, pady=8)
    root.mainloop()


def main():
    if len(sys.argv) >= 2:
        def show(frac):
            print(f"\r{frac * 100:5.1f}%", end="", flush=True)
        try:
            out, total, mode = convert(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None, show)
            print(f"\nOK: {out} ({total} setores, {mode})")
        except Exception as e:
            print(f"\nErro: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        run_gui()


if __name__ == "__main__":
    main()
