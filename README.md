# Pantree
 
A home food inventory app. Photograph a grocery receipt, and Pantree reads it, cleans up the cryptic item names, and adds everything to your pantry list, so you can see what you have and waste less food.

## Example
<img width="1469" height="775" alt="Screenshot 2026-12-11 at 7 59 28 PM" src="https://github.com/user-attachments/assets/fc1349b2-3215-436c-9f3e-2f818e7ca6a1" />

 
## Features
 
- **Scan a receipt.** Upload a photo (JPEG, PNG or HEIC) and every line item is added at once through OCR.
- **Readable item names.** Receipt text like `E 6101960 KS SPIN RAV` becomes `Kirkland Spinach Ravioli`. The original text is kept alongside the cleaned version.
- **Manual entry.** Add a single item with a price (optional), quantity, expiration date and storage location (fridge, cabinet or freezer).
- **Inventory view.** All items in one table, plus a history of uploaded receipts with a detail page for each.
- **JSON API.** Receipts and users are also available under `/api`, with interactive docs at `/docs`.
## Tech stack
 
| Area | Tools |
|---|---|
| Backend | Python, FastAPI, Pydantic v2 |
| Database | SQLite through SQLAlchemy 2.0 |
| Frontend | Jinja2 templates, Bootstrap 5.3, DM Sans |
| Images | Pillow, pillow-heif (EXIF rotation and resizing before upload) |
| OCR | [Asprise Receipt OCR API](https://ocr.asprise.com/) |
 
## Getting started
 
Developed on Python 3.15. Check your own version with `python --version`.
 
```bash
git clone <your-repo-url>
cd pantree/server
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then add your API key
uvicorn main:app --reload
```
 
Open http://127.0.0.1:8000.
 
On first run the app creates `pantree.db` and the `media/` folder automatically.
 
### Configuration
 
| Variable | Purpose | Default |
|---|---|---|
| `ASPRISE_API_KEY` | API key for receipt OCR | `TEST` (shared demo key, limited and rate-limited) |
 
## How it works
 
1. **Upload.** The receipt image is rotated using its EXIF data, downscaled to at most 2000 px, and saved as a JPEG (`image_utils.py`).
2. **OCR.** The image is sent to the Asprise API, which returns the merchant, date, total and line items (`ocr.py`). Failures are raised as an `OCRError` and shown as a readable error page.
3. **Clean-up.** Item descriptions go through `text_utils.py`: store item numbers and trailing price fragments are stripped with regular expressions, then abbreviations (`KS` to Kirkland, `ORG` to Organic) are expanded from `abbreviations.txt`.
4. **Store.** The receipt and its items are validated with Pydantic and saved with SQLAlchemy.
## Design decisions
 
- **Raw and cleaned text are both stored.** OCR output is messy, and the cleaning rules will keep improving. Keeping `raw_description` and `raw_retailer` means old data can be re-cleaned later without re-scanning.
- **Pydantic schemas and SQLAlchemy models are separate.** Schemas validate input and shape responses, and models map to tables, so API changes don't force database changes.
- **Two kinds of routes.** HTML forms post to page routes (`/items`, `/upload`) that redirect after saving. JSON clients use `/api/...` routes. Browsers can't send JSON from a plain form, so each has its own endpoint.
- **Optional fields where real data is incomplete.** Receipts don't print expiration dates or storage locations, so those fields are nullable and can be filled in later.
## Project structure
 
```
server/
  main.py            routes and error handlers
  models.py          SQLAlchemy tables
  schemas.py         Pydantic validation schemas
  ocr.py             receipt OCR client
  image_utils.py     image resizing and rotation
  text_utils.py      description and retailer cleanup
  abbreviations.txt  abbreviation table
  templates/         Jinja2 pages
  static/            CSS and icons
```
 
## Known limitations
 
- No user accounts yet, so all data is shared.
- Receipt photos are sent to a third-party OCR service. Don't upload receipts you wouldn't want processed externally.
- The abbreviation list is small and based on one store's receipts.
- The schema is created with `create_all`, so changing a model requires deleting the database. There are no migrations yet.
## Roadmap
 
- [ ] Edit and delete items and receipts
- [ ] Highlight items that expire soon
- [ ] User accounts
- [ ] Recipe suggestions based on what's in the pantry
