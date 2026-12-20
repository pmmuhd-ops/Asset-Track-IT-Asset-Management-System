# AssetTrack — IT Asset Management

AssetTrack is a lightweight, open-source IT asset management dashboard for small IT teams. Track laptops, desktops, printers, POS devices, networking equipment and other company assets from one responsive interface.

## Features

- **Dashboard:** asset totals, assigned/available/maintenance counts, warranty reminders and category distribution.
- **Asset inventory:** create, edit, search, filter and delete asset records.
- **Assignment tracking:** record the assigned employee and physical location.
- **Maintenance history:** log service date, work description, cost and technician/vendor.
- **CSV export:** download the current asset register for reporting.
- **Local-first storage:** SQLite database is created automatically.
- **Responsive UI:** works on desktop, tablet and mobile.
- **Sample data:** first launch seeds a few example assets so the dashboard is not empty.

## Tech stack

- Python 3.10+
- Flask
- SQLite
- HTML, CSS and vanilla JavaScript

No Node.js, frontend build step or external database server is required.

## Requirements

- Python 3.10 or newer
- pip
- A modern browser

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/assettrack.git
cd assettrack
```

### 2. Create and activate a virtual environment

**Windows PowerShell**
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Start the application

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

The SQLite database (`assettrack.db`) is created automatically on first launch. The app inserts sample records only when the database has no assets.

Stop the server with `Ctrl+C`.

## Using AssetTrack

1. Open **All assets** to browse the inventory.
2. Select **Add asset** to register equipment. Asset tag, name and category are required.
3. Use **Edit** to update an asset's details or assignment.
4. Use **Log** to add a maintenance record.
5. Search by tag, name, category, brand, model, serial number, assignee or location.
6. Use the filters to narrow the inventory.
7. Select the download icon to export the full inventory as CSV.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/dashboard` | Dashboard statistics |
| `GET` | `/api/assets` | List assets; supports `q`, `status`, `category` |
| `POST` | `/api/assets` | Create an asset |
| `PUT` | `/api/assets/<id>` | Update an asset |
| `DELETE` | `/api/assets/<id>` | Delete an asset and its maintenance records |
| `GET` | `/api/assets/<id>/maintenance` | List maintenance records |
| `POST` | `/api/assets/<id>/maintenance` | Add a maintenance record |
| `GET` | `/api/export.csv` | Export assets as CSV |

### Example: create an asset

```bash
curl -X POST http://127.0.0.1:5000/api/assets \
  -H "Content-Type: application/json" \
  -d '{
    "asset_tag": "AT-2001",
    "name": "Lenovo ThinkPad T14",
    "category": "Laptop",
    "brand": "Lenovo",
    "model": "ThinkPad T14",
    "status": "Available",
    "condition": "Good",
    "location": "Riyadh HQ"
  }'
```

## Project structure

```text
assettrack/
├── app.py
├── requirements.txt
├── README.md
├── LICENSE
├── .gitignore
├── templates/
│   └── index.html
└── static/
    ├── app.js
    └── styles.css
```

## Data and security notes

- This is a starter application intended for local use, demos and further development.
- There is currently no login, role-based access control, audit log, CSRF protection or production deployment configuration.
- Do not expose this development server directly to the public internet or store sensitive company information in it without adding authentication, authorization, secure deployment settings, backups and appropriate security controls.
- The local SQLite database is excluded from Git by `.gitignore`. Back it up separately if you need to preserve your records.
- The dashboard uses sample records on first launch. Delete those records from the UI if you want to start with a clean inventory.

## Roadmap

- User authentication and roles
- Asset assignment history and approvals
- QR code labels and barcode scanning
- Warranty and maintenance email notifications
- Attachments, invoices and purchase documents
- Audit log and bulk import
- Docker deployment and automated tests

## Contributing

Contributions, bug reports and feature requests are welcome. For larger changes, open an issue first to discuss the proposal. Keep pull requests focused and include clear reproduction steps or screenshots where relevant.

## License

Released under the [MIT License](LICENSE).
