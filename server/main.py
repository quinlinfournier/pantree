
from pathlib import Path
from typing import Annotated

from fastapi import (
    Depends,
    FastAPI,
    Form,
    HTTPException,
    Request,
    UploadFile,
    status,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

import models
from database import Base, engine, get_db
from ocr import OCRError, ocr
from schemas import (
    ItemCreate,
    ReceiptCreate,
    ReceiptResponse,
    UserCreate,
    UserResponse,
)

from text_utils import clean_description, clean_title

DATA_DIR = Path(__file__).parent / "data"

Base.metadata.create_all(bind=engine)

app = FastAPI()

Path("media").mkdir(exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/media", StaticFiles(directory="media"), name="media")

templates = Jinja2Templates(directory="templates")


@app.get("/", include_in_schema=False)
@app.get("/home", include_in_schema=False)
def home(request: Request, db: Annotated[Session, Depends(get_db)]):
    items = db.execute(select(models.Item)).scalars().all()

    return templates.TemplateResponse(request, "home.html", {"title": "Home", "items": items})

@app.get("/items/{item_id}", include_in_schema=False)
def info(request: Request, item_id: int, db: Annotated[Session, Depends(get_db)]):
    item = db.get(models.Item, item_id)
    return templates.TemplateResponse(request, "item.html", {"title": "Item", "item": item})

@app.post("/upload")
def upload_receipt(db:Annotated[Session, Depends(get_db)], receipt_image: UploadFile):
    try:
        r = ocr(receipt_image )
    except OCRError as e:
        raise HTTPException(status_code=422, detail=str(e))

    data = ReceiptCreate( 
        retailer=clean_title(r.get("merchant_name")),
        raw_retailer=r.get("merchant_name"),
        currency=r.get("currency"), total=r.get("total"),
        purchase_date=r.get("date"),
        items=[ItemCreate(
            description=clean_description(i["description"]),
            raw_description=i["description"],
            amount=i.get("amount")

        ) 
        for i in r.get("items",[])])
    receipt = save_receipt(db, data)
    db.add(receipt)
    db.commit()
    db.refresh(receipt)
    return RedirectResponse(url=f"/receipts/{receipt.id}", status_code=303)

def save_receipt(db: Annotated[Session, Depends(get_db)], data: ReceiptCreate):
    receipt = models.Receipt(**data.model_dump(exclude={"items"}))

    receipt.items = [models.Item(**item.model_dump()) for item in data.items]

    return receipt

# Add a single item to the database
@app.post("/items", include_in_schema=False)
def create_item(item: Annotated[ItemCreate, Form()], db: Annotated[Session, Depends(get_db)]):
    db.add(models.Item(**item.model_dump()))
    db.commit()
    return RedirectResponse(url="/home", status_code=303)

@app.get("/receipts/{receipt_id}", include_in_schema=False)
def receipt_page(request: Request ,receipt_id: int, db: Annotated[Session, Depends(get_db)]):
    results = db.execute(select(models.Receipt).where(models.Receipt.id == receipt_id))
    receipt = results.scalars().first()
    if receipt:
        title = receipt.retailer[:50]
        return templates.TemplateResponse(request, "receipt.html", {"receipt": receipt, "title": title})
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt not found")

#TODO: Update item
@app.post("/items/{item_id}/update", include_in_schema=False)
def update_item(item_id: int, data: Annotated[ItemCreate, Form()], db: Annotated[Session, Depends(get_db)]):
    item = db.get(models.Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="item not found")
    for field, value in data.model_dump(exclude={"raw_description"}).items():

        setattr(item, field, value)
    db.commit()
    return RedirectResponse(url=f"/items/{item_id}", status_code=303)

# Delete Item
@app.post("/items/{item_id}/delete", include_in_schema=False)
def delete_item(item_id: int, db: Annotated[Session, Depends(get_db)]):
    item = db.get(models.Item, item_id)
    if item.quantity > 1:
        item.quantity -= 1
        db.commit()
        return RedirectResponse(url="/home", status_code=303)
    else:
        if not item: 
            raise HTTPException(status_code=404, detail="Item not found")
        db.delete(item)
        db.commit()
        return RedirectResponse(url="/home", status_code=303)

@app.post("/api/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED,)
def create_user(user: UserCreate, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.User).where(models.User.username == user.username))
    existing_user = result.scalars().first()

    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already exists", )

    result = db.execute(select(models.User).where(models.User.email == user.email))
    existing_email = result.scalars().first()

    if existing_email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already exists", )

    new_user = models.User(
        username=user.username,
        email=user.email,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.get("/api/users/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if user:
        return user

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


@app.get("/api/receipts", response_model=list[ReceiptResponse])
def get_receipts(db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.Receipt))
    receipts = result.scalars().all()
    return receipts

@app.post("/api/receipts", response_model=ReceiptResponse, status_code=status.HTTP_201_CREATED,)
def create_receipt(data: ReceiptCreate, db: Annotated[Session, Depends(get_db)]) -> models.Receipt:

    receipt = models.Receipt(**data.model_dump(exclude={"items"}))

    receipt.items = [models.Item(**item.model_dump()) for item in data.items]
    db.add(receipt)
    db.commit()
    db.refresh(receipt)
    return receipt


@app.get("/api/receipts/{receipt_id}", response_model=ReceiptResponse)
def get_receipt(receipt_id: int, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.Receipt).where(models.Receipt.id == receipt_id))
    receipt = result.scalars().first()
    if receipt:
        return receipt
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt no found")

# Displays all the uploaded Receipts in the database

@app.get("/history")
def history(request: Request, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.Receipt))
    receipts = result.scalars().all()
    return templates.TemplateResponse(request, "history.html", {"receipts": receipts, "title": "Home"})



@app.exception_handler(StarletteHTTPException)
def general_http_exception_handler(request: Request, exception: StarletteHTTPException):
    message = (
        exception.detail
        if exception.detail
        else "An error occured. Please check your request and try again."
    )

    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=exception.status_code,
            content={"detail": message},
        )
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": exception.status_code,
            "title": exception.status_code,
            "message": message,
        },
        status_code=exception.status_code,
    )

@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exception: RequestValidationError):
    print(exception.errors())
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exception.errors()},
        )
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "title": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "message": "Invalid request. Please check your input and try again."
        },
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )


