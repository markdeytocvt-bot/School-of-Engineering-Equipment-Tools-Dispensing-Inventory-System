
# EngInventory v1.0.0

## School of Engineering Equipment & Tools Dispensing Inventory System

EngInventory is an offline Windows desktop application designed to manage laboratory equipment, borrowing, reservations, returns, and inventory records. It demonstrates the practical application of data structures and algorithms in an inventory management system.

## Features

- Equipment registration with specifications and photographs
- Automatic generation of equipment IDs
- Live name prefix search, exact ID search, and category filtering
- Sorted inventory browsing
- Equipment borrowing and return management
- FIFO reservation and waitlist management
- Automatic promotion of waiting borrowers
- Overdue loan monitoring
- Undo last return transaction
- Administrator, Student, and Faculty accounts
- Account management and role-based access
- Secure password hashing
- CSV inventory and borrowing history reports
- Database and image backup and restoration
- Audit logging
- Single-instance restriction
- Offline operation
- Standalone Windows installer

## Technologies Used

- Python 3.14.7
- Tkinter - Graphical user interface
- SQLite - Local database
- Pillow - Image processing
- PBKDF2-HMAC-SHA256 - Password hashing
- PyInstaller 6.22.3 - Application packaging
- Inno Setup 6.7.3 - Windows installer creation

## Data Structures and Algorithms

| Data Structure | Application |
|---|---|
| Hash Table | Equipment ID and serial number lookup |
| AVL Tree | Sorted inventory and range queries |
| Trie | Live name prefix search |
| Queue | FIFO equipment waitlist |
| Stack | Undo last return transaction |
| Min-Heap | Overdue loan prioritization |
| Linked List | Active loan management |
| Merge Sort | Sorting report exports |
| Binary Search | Category lookup |

All nine required data structures and algorithms are implemented from scratch in separate source modules.

## Project Structure

    EngInventory/
    ├── assets/
    ├── build/
    │   ├── EngInventory.spec
    │   └── installer.iss
    ├── docs/
    ├── src/
    │   ├── db/
    │   ├── dsa/
    │   ├── models/
    │   ├── services/
    │   ├── ui/
    │   └── main.py
    ├── tests/
    ├── build_windows.bat
    ├── run_windows.bat
    ├── requirements.txt
    └── README.md

## Installation for End Users

1. Open EngInventory_Setup_1.0.0.exe.
2. Follow the installation instructions.
3. Create a desktop shortcut if desired.
4. Launch EngInventory.
5. Create an administrator account during the first launch.

Python and development tools are not required to run the installed application. The system operates entirely offline.

## Running from Source Code

Requirements:

- Windows computer
- Python 3.14 with Tkinter
- Pip

Open Command Prompt inside the project folder.

Create a virtual environment:

    python -m venv .venv

Install dependencies:

    .venv\Scripts\python.exe -m pip install -r requirements.txt

Run the application:

    .venv\Scripts\python.exe src\main.py

## Running Automated Tests

    .venv\Scripts\python.exe -m unittest discover -s tests -v

## Running Performance Tests

    .venv\Scripts\python.exe tests\benchmark.py

The benchmark generates 5,000 synthetic equipment records in a temporary database without modifying the application's existing records.

## Building the Windows Installer

Install PyInstaller:

    .venv\Scripts\python.exe -m pip install pyinstaller

Install Inno Setup 6.

Run the build script:

    build_windows.bat

The standalone application is generated in:

    dist\EngInventory\

The Windows installer is generated in:

    dist\installer\EngInventory_Setup_1.0.0.exe

## Testing Results

| Test | Windows Result |
|---|---|
| Automated tests | 15/15 passed |
| Automated test execution time | 12.247 seconds |
| Performance dataset | 5,000 records |
| Linear search median | 0.15595 ms |
| Binary search median | 0.0026 ms |
| Hash Table lookup median | 0.0016 ms |
| Maximum exact search time | 1.133 ms |
| Maximum prefix search time | 32.1131 ms |
| Maximum category filtering time | 0.7554 ms |
| Average interactive startup | 0.957 seconds |
| Password hashing | Passed |
| Single-instance restriction | Passed |
| Database integrity | Passed |
| Audit logging | Passed |
| Windows installation | Passed |
| Offline operation | Passed |

All measured service-level search operations completed below the required 100 ms threshold. The measured source-based application startup time also met the required five-second limit.

## Local Data Storage

Application data is stored in:

    %LOCALAPPDATA%\EngInventory\

The directory contains the SQLite database, equipment images, thumbnails, backups, and audit logs.

Passwords are secured using PBKDF2-HMAC-SHA256 with individual salts and 600,000 iterations.

## Limitations

- The application is intended for local, single-computer operation.
- Internet-based synchronization and email notifications are not included.
- Password recovery is not currently supported.
- Damaged equipment is excluded from available inventory.
- Lost equipment is deducted from the total inventory.
- The Windows installer is not digitally signed and may trigger a Windows SmartScreen warning.

## Version

Version 1.0.0

Developed as a Discrete Structures 2 academic project.
