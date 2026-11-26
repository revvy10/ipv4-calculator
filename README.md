IPv4 Calculator

A simple, dependency-free IPv4 calculator for networking students and lab work. It converts between binary and dotted-decimal, calculates subnet details, and splits a network into smaller subnets.

It comes in two versions that do the same things:

Desktop app (Linux): a small Tkinter GUI, also available as a standalone executable.
Web app: a single HTML file that runs in any browser, with no server and no internet needed.
Features
Binary ⇄ IPv4 conversion
Dotted decimal to 32-bit binary, and back.
Binary input can include dots or spaces, or none.
Clear error messages for invalid input (octet over 255, wrong bit length, and so on).
Subnet calculator
Accepts a dotted mask (255.255.255.0) or CIDR (/24), or 10.0.0.5/20 typed straight into the IP field.
Shows network address, broadcast address, first and last usable host, wildcard mask, total addresses, usable hosts, binary forms, and address class and type (private, loopback, link-local, multicast, and so on).
Handles /31 and /32 correctly.
Subnet splitting
Split a network by number of subnets or by hosts needed per subnet.
Lists every resulting subnet with its network, host range, and broadcast address (first 256 shown for large splits).
Screens
Tab	What it does
Binary / IPv4	Convert addresses in either direction
Subnetting	Calculate subnet details and split networks
Getting started
Option 1: Web version

Download ipv4-calculator.html and open it in a browser. That's it.

Option 2: Linux executable

Download the ipv4-calculator binary from the Releases page, then:

bash
chmod +x ipv4-calculator
./ipv4-calculator

The binary is built for 64-bit (x86_64) Linux and bundles Python and Tkinter, so nothing else needs to be installed. It was built on Ubuntu 24.04, so a similarly recent distribution is safest.

Option 3: Run from source

Requires Python 3.8 or newer with Tkinter.

bash
# Debian / Ubuntu, if Tkinter is missing
sudo apt install python3-tk

python3 ipv4calc.py
Examples

Convert

192.168.1.10  ->  11000000.10101000.00000001.00001010

Subnet 192.168.1.10/24

Network address    192.168.1.0
Broadcast address  192.168.1.255
First usable host  192.168.1.1
Last usable host   192.168.1.254
Usable hosts       254

Split 10.0.1.0/25 into 4 subnets

#	Network	Host range	Broadcast
1	10.0.1.0/27	10.0.1.1 - 10.0.1.30	10.0.1.31
2	10.0.1.32/27	10.0.1.33 - 10.0.1.62	10.0.1.63
3	10.0.1.64/27	10.0.1.65 - 10.0.1.94	10.0.1.95
4	10.0.1.96/27	10.0.1.97 - 10.0.1.126	10.0.1.127
Building the executable
bash
pip install pyinstaller
pyinstaller --onefile --windowed --name ipv4-calculator ipv4calc.py

The binary is created in dist/.

Project structure
.
├── ipv4calc.py            # Desktop app (Tkinter) and calculation logic
├── ipv4-calculator.html   # Web version (single file)
├── README.md
└── LICENSE
Notes
IPv4 only. IPv6 is not supported.
The calculation logic is separated from the GUI in ipv4calc.py, so the functions (ip_to_int, subnet_info, split_network, and others) can be imported and reused.
License

Released under the MIT License.
