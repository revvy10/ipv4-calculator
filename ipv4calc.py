#!/usr/bin/env python3
"""Simple IPv4 calculator: binary <-> IPv4 conversion and subnetting."""
import tkinter as tk
from tkinter import ttk


# ---------------------------------------------------------------- logic
def ip_to_int(s):
    parts = s.strip().split(".")
    if len(parts) != 4:
        raise ValueError("IPv4 address must have 4 parts separated by dots.")
    n = 0
    for p in parts:
        if not (p.isdigit() and 1 <= len(p) <= 3):
            raise ValueError('Invalid octet: "%s".' % p)
        v = int(p)
        if v > 255:
            raise ValueError("Octet out of range (0-255): %d." % v)
        n = n * 256 + v
    return n


def int_to_ip(n):
    return ".".join(str((n >> s) & 255) for s in (24, 16, 8, 0))


def int_to_bin(n, dots=True):
    s = format(n, "032b")
    return ".".join(s[i:i + 8] for i in range(0, 32, 8)) if dots else s


def bin_to_int(s):
    clean = s.replace(".", "").replace(" ", "").strip()
    if not clean or any(c not in "01" for c in clean):
        raise ValueError("Binary input may only contain 0, 1, dots and spaces.")
    if len(clean) != 32:
        raise ValueError("Binary input must be exactly 32 bits (got %d)." % len(clean))
    return int(clean, 2)


def cidr_to_mask(c):
    return (0xFFFFFFFF << (32 - c)) & 0xFFFFFFFF if c else 0


def mask_to_cidr(mask):
    b = int_to_bin(mask, False)
    if "01" in b:
        raise ValueError("Subnet mask is not valid (ones must be contiguous).")
    return b.count("1")


def parse_mask(s):
    s = s.strip()
    t = s.lstrip("/")
    if t.isdigit() and "." not in s:
        c = int(t)
        if c > 32:
            raise ValueError("CIDR must be between 0 and 32.")
        return c
    return mask_to_cidr(ip_to_int(s))


def ip_class(n):
    a = n >> 24
    if a < 128:
        return "A"
    if a < 192:
        return "B"
    if a < 224:
        return "C"
    if a < 240:
        return "D (multicast)"
    return "E (reserved)"


def ip_type(n):
    a, b = n >> 24, (n >> 16) & 255
    if a == 10 or (a == 172 and 16 <= b <= 31) or (a == 192 and b == 168):
        return "Private"
    if a == 127:
        return "Loopback"
    if a == 169 and b == 254:
        return "Link-local (APIPA)"
    if 224 <= a <= 239:
        return "Multicast"
    if a >= 240:
        return "Reserved"
    if a == 0:
        return "This network"
    return "Public"


def subnet_info(ip, cidr):
    mask = cidr_to_mask(cidr)
    wildcard = ~mask & 0xFFFFFFFF
    network = ip & mask
    broadcast = network | wildcard
    total = 2 ** (32 - cidr)
    if cidr == 32:
        usable, first, last = 1, network, network
    elif cidr == 31:
        usable, first, last = 2, network, broadcast
    else:
        usable, first, last = total - 2, network + 1, broadcast - 1
    return dict(cidr=cidr, mask=mask, wildcard=wildcard, network=network,
                broadcast=broadcast, total=total, usable=usable,
                first=first, last=last)


def split_network(ip, cidr, mode, value, limit=256):
    """Return (new_cidr, count, rows). rows = list of subnet_info dicts."""
    base = subnet_info(ip, cidr)
    if value < 1:
        raise ValueError("Enter a value of 1 or more.")
    if mode == "subnets":
        new_cidr = cidr + (value - 1).bit_length()
        if new_cidr > 32:
            raise ValueError("Cannot create that many subnets from a /%d network." % cidr)
    else:
        host_bits = 1
        while 2 ** host_bits - 2 < value and host_bits < 32:
            host_bits += 1
        new_cidr = 32 - host_bits
        if new_cidr < cidr:
            raise ValueError("A /%d network cannot hold subnets with %d usable hosts."
                             % (cidr, value))
    count = 2 ** (new_cidr - cidr)
    size = 2 ** (32 - new_cidr)
    rows = [subnet_info(base["network"] + i * size, new_cidr)
            for i in range(min(count, limit))]
    return new_cidr, count, rows


# ------------------------------------------------------------------ GUI
class App(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=10)
        self.pack(fill="both", expand=True)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        self.build_converter(nb)
        self.build_subnet(nb)

    # ---- converter tab
    def build_converter(self, nb):
        f = ttk.Frame(nb, padding=12)
        nb.add(f, text="Binary / IPv4")
        f.columnconfigure(0, weight=1)

        self.dotted = tk.StringVar()
        self.binary = tk.StringVar()
        self.conv_err = tk.StringVar()

        ttk.Label(f, text="IPv4 address (dotted decimal)").grid(row=0, column=0, sticky="w")
        e1 = ttk.Entry(f, textvariable=self.dotted, font="TkFixedFont")
        e1.grid(row=1, column=0, sticky="ew", pady=(2, 4))
        ttk.Button(f, text="Convert to binary", command=self.to_bin).grid(row=2, column=0, sticky="w")

        ttk.Label(f, text="Binary (32 bits, dots/spaces optional)").grid(
            row=3, column=0, sticky="w", pady=(14, 0))
        e2 = ttk.Entry(f, textvariable=self.binary, font="TkFixedFont")
        e2.grid(row=4, column=0, sticky="ew", pady=(2, 4))

        btns = ttk.Frame(f)
        btns.grid(row=5, column=0, sticky="w")
        ttk.Button(btns, text="Convert to IPv4", command=self.to_dec).pack(side="left")
        ttk.Button(btns, text="Clear", command=self.clear_conv).pack(side="left", padx=6)

        ttk.Label(f, textvariable=self.conv_err, foreground="#b00020").grid(
            row=6, column=0, sticky="w", pady=(10, 0))
        e1.bind("<Return>", lambda _e: self.to_bin())
        e2.bind("<Return>", lambda _e: self.to_dec())

    def to_bin(self):
        self.conv_err.set("")
        try:
            self.binary.set(int_to_bin(ip_to_int(self.dotted.get())))
        except ValueError as e:
            self.conv_err.set(str(e))

    def to_dec(self):
        self.conv_err.set("")
        try:
            self.dotted.set(int_to_ip(bin_to_int(self.binary.get())))
        except ValueError as e:
            self.conv_err.set(str(e))

    def clear_conv(self):
        self.dotted.set("")
        self.binary.set("")
        self.conv_err.set("")

    # ---- subnet tab
    def build_subnet(self, nb):
        f = ttk.Frame(nb, padding=12)
        nb.add(f, text="Subnetting")
        f.columnconfigure(1, weight=1)

        self.sub_ip = tk.StringVar()
        self.sub_mask = tk.StringVar()
        self.sub_err = tk.StringVar()
        self.split_mode = tk.StringVar(value="Number of subnets")
        self.split_val = tk.StringVar(value="4")
        self.split_info = tk.StringVar()

        ttk.Label(f, text="IP address").grid(row=0, column=0, sticky="w")
        e1 = ttk.Entry(f, textvariable=self.sub_ip, font="TkFixedFont")
        e1.grid(row=0, column=1, sticky="ew", padx=6, pady=2)
        ttk.Label(f, text="Mask or /CIDR").grid(row=1, column=0, sticky="w")
        e2 = ttk.Entry(f, textvariable=self.sub_mask, font="TkFixedFont")
        e2.grid(row=1, column=1, sticky="ew", padx=6, pady=2)
        ttk.Label(f, text="Tip: you can also type 10.0.0.5/20 in the IP field",
                  foreground="#666").grid(row=2, column=1, sticky="w", padx=6)

        ttk.Button(f, text="Calculate", command=self.calc).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Label(f, textvariable=self.sub_err, foreground="#b00020").grid(
            row=4, column=0, columnspan=2, sticky="w")

        self.result = tk.Text(f, height=13, font="TkFixedFont", wrap="none",
                              state="disabled", relief="flat", background="#f3f3f3",
                              foreground="#111")
        self.result.grid(row=5, column=0, columnspan=2, sticky="ew", pady=6)

        ttk.Separator(f).grid(row=6, column=0, columnspan=2, sticky="ew", pady=8)

        sp = ttk.Frame(f)
        sp.grid(row=7, column=0, columnspan=2, sticky="w")
        ttk.Label(sp, text="Split by").pack(side="left")
        ttk.Combobox(sp, textvariable=self.split_mode, state="readonly", width=22,
                     values=["Number of subnets", "Hosts per subnet"]).pack(side="left", padx=6)
        ttk.Entry(sp, textvariable=self.split_val, width=8).pack(side="left")
        ttk.Button(sp, text="Split", command=self.split).pack(side="left", padx=6)

        ttk.Label(f, textvariable=self.split_info).grid(
            row=8, column=0, columnspan=2, sticky="w", pady=(6, 2))

        cols = ("n", "net", "range", "bcast")
        tree_frame = ttk.Frame(f)
        tree_frame.grid(row=9, column=0, columnspan=2, sticky="nsew")
        f.rowconfigure(9, weight=1)
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=8)
        for c, t, w in (("n", "#", 40), ("net", "Network", 140),
                        ("range", "Host range", 260), ("bcast", "Broadcast", 120)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w")
        sb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        e1.bind("<Return>", lambda _e: self.calc())
        e2.bind("<Return>", lambda _e: self.calc())

    def read_inputs(self):
        ip_s = self.sub_ip.get().strip()
        mask_s = self.sub_mask.get().strip()
        if "/" in ip_s:
            ip_s, slash = ip_s.split("/", 1)
            mask_s = mask_s or slash
        if not ip_s:
            raise ValueError("Enter an IP address.")
        if not mask_s:
            raise ValueError("Enter a subnet mask or CIDR prefix.")
        return ip_to_int(ip_s), parse_mask(mask_s)

    def set_result(self, text):
        self.result.configure(state="normal")
        self.result.delete("1.0", "end")
        self.result.insert("1.0", text)
        self.result.configure(state="disabled")

    def calc(self):
        self.sub_err.set("")
        try:
            ip, cidr = self.read_inputs()
        except ValueError as e:
            self.sub_err.set(str(e))
            self.set_result("")
            return
        s = subnet_info(ip, cidr)
        rows = [
            ("IP address", int_to_ip(ip)),
            ("IP (binary)", int_to_bin(ip)),
            ("Class / type", "%s / %s" % (ip_class(ip), ip_type(ip))),
            ("Subnet mask", "%s  (/%d)" % (int_to_ip(s["mask"]), cidr)),
            ("Mask (binary)", int_to_bin(s["mask"])),
            ("Wildcard mask", int_to_ip(s["wildcard"])),
            ("Network address", int_to_ip(s["network"])),
            ("Broadcast address", int_to_ip(s["broadcast"])),
            ("First usable host", int_to_ip(s["first"])),
            ("Last usable host", int_to_ip(s["last"])),
            ("Total addresses", "{:,}".format(s["total"])),
            ("Usable hosts", "{:,}".format(s["usable"])),
        ]
        self.set_result("\n".join("%-18s %s" % r for r in rows))

    def split(self):
        self.sub_err.set("")
        self.split_info.set("")
        self.tree.delete(*self.tree.get_children())
        try:
            ip, cidr = self.read_inputs()
            try:
                value = int(self.split_val.get())
            except ValueError:
                raise ValueError("Enter a whole number for the split value.")
            mode = "subnets" if self.split_mode.get().startswith("Number") else "hosts"
            new_cidr, count, rows = split_network(ip, cidr, mode, value)
        except ValueError as e:
            self.sub_err.set(str(e))
            return
        for i, s in enumerate(rows, 1):
            if s["first"] == s["last"]:
                rng = int_to_ip(s["first"])
            else:
                rng = "%s - %s" % (int_to_ip(s["first"]), int_to_ip(s["last"]))
            self.tree.insert("", "end", values=(
                i, "%s/%d" % (int_to_ip(s["network"]), new_cidr), rng,
                int_to_ip(s["broadcast"])))
        info = "%s subnets of /%d (mask %s), %s usable hosts each." % (
            "{:,}".format(count), new_cidr, int_to_ip(cidr_to_mask(new_cidr)),
            "{:,}".format(rows[0]["usable"]))
        if count > len(rows):
            info += " Showing the first %d." % len(rows)
        self.split_info.set(info)


def main():
    root = tk.Tk()
    root.title("IPv4 Calculator")
    root.geometry("680x720")
    root.minsize(560, 560)
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
