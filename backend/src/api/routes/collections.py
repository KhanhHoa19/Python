"""Collections of books: members' own lists and the public ones administrators curate."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response

from src.api.deps import current_user, visible_book
from src.api.schemas.collection_schemas import (
    CollectionBookResponse,
    CollectionDetailResponse,
    CollectionRequest,
    CollectionResponse,
    CollectionUpdate,
)
from src.core.audit import audit
from src.core.auth.users import SqlUserRepository, User
from src.core.ingestion.covers import cover_url
from src.core.storage.db import get_db_engine
from src.core.storage.repositories import SqlCollectionRepository

router = APIRouter(tags=["collections"])

MAX_PER_MEMBER = 50


def _owner_names(engine, owner_ids: set[int]) -> dict[int, str]:
    repo = SqlUserRepository(engine)
    names: dict[int, str] = {}
    for owner_id in owner_ids:
        owner = repo.get_by_id(owner_id)
        names[owner_id] = (owner.full_name or owner.username) if owner else ""
    return names


def _response(row: dict, user: User, names: dict[int, str]) -> CollectionResponse:
    return CollectionResponse(
        id=row["id"], name=row["name"], description=row["description"], is_public=row["is_public"], is_mine=row["owner_id"] == user.id,
        owner_name=names.get(row["owner_id"]) if row["is_public"] else None, book_count=row.get("book_count", 0),
        has_book=row.get("has_book", False), covers=[u for u in (cover_url(c) for c in row.get("covers", [])) if u],
    )


def _readable(engine, collection_id: int, user: User) -> dict:
    """The collection if the user may see it: a public one, or their own. Someone else's private list looks missing."""
    row = SqlCollectionRepository(engine).get(collection_id)
    if row is None or not (row["is_public"] or row["owner_id"] == user.id):
        raise HTTPException(404, f"Collection {collection_id} not found")
    return row


def _editable(engine, collection_id: int, user: User) -> dict:
    row = _readable(engine, collection_id, user)
    if row["owner_id"] != user.id and not (row["is_public"] and user.is_admin):
        raise HTTPException(403, "You cannot change this collection.")
    return row


@router.get("", response_model=list[CollectionResponse])
def list_collections(book_id: int | None = None, user: User = Depends(current_user)) -> list[CollectionResponse]:
    """The caller's own collections and the public ones. With `book_id`, `has_book` says which already hold that book."""
    engine = get_db_engine()
    rows = SqlCollectionRepository(engine).list_visible(user.id, book_id)
    names = _owner_names(engine, {r["owner_id"] for r in rows if r["is_public"]})
    return [_response(r, user, names) for r in rows]


@router.post("", status_code=201, response_model=CollectionResponse)
def create_collection(req: CollectionRequest, user: User = Depends(current_user)) -> CollectionResponse:
    engine = get_db_engine()
    repo = SqlCollectionRepository(engine)
    if req.is_public and not user.is_admin:
        raise HTTPException(403, "Only an administrator can publish a collection.")
    if not user.is_admin and sum(1 for r in repo.list_visible(user.id) if r["owner_id"] == user.id) >= MAX_PER_MEMBER:
        raise HTTPException(400, f"You can have at most {MAX_PER_MEMBER} collections.")
    public = user.is_admin or req.is_public  # an administrator has no private lists
    collection_id = repo.create(user.id, req.name, req.description, public)
    audit(engine, user, "Tạo bộ sưu tập", req.name)
    row = repo.get(collection_id)
    assert row is not None
    return _response({**row, "book_count": 0}, user, {user.id: user.full_name or user.username})


@router.get("/{collection_id}", response_model=CollectionDetailResponse)
def get_collection(collection_id: int, user: User = Depends(current_user)) -> CollectionDetailResponse:
    engine = get_db_engine()
    row = _readable(engine, collection_id, user)
    books = SqlCollectionRepository(engine).books(collection_id, user.id)
    names = _owner_names(engine, {row["owner_id"]}) if row["is_public"] else {}
    base = _response({**row, "book_count": len(books), "covers": [b["cover_path"] for b in books[:4] if b["cover_path"]]}, user, names)
    return CollectionDetailResponse(**base.model_dump(), books=[
        CollectionBookResponse(id=b["id"], title=b["title"], author=b["author"], cover_url=cover_url(b["cover_path"]), category=b["category"],
                               total_chapters=b["total_chapters"], total_words=b["total_words"]) for b in books])


@router.patch("/{collection_id}", response_model=CollectionResponse)
def update_collection(collection_id: int, req: CollectionUpdate, user: User = Depends(current_user)) -> CollectionResponse:
    engine = get_db_engine()
    row = _editable(engine, collection_id, user)
    if req.name is None and req.description is None:
        raise HTTPException(400, "Send a name and/or a description.")
    SqlCollectionRepository(engine).update(collection_id, req.name, req.description)
    audit(engine, user, "Sửa bộ sưu tập", row["name"] if req.name is None else req.name)
    return get_collection(collection_id, user)


@router.delete("/{collection_id}", status_code=204)
def delete_collection(collection_id: int, user: User = Depends(current_user)) -> Response:
    engine = get_db_engine()
    row = _editable(engine, collection_id, user)
    SqlCollectionRepository(engine).delete(collection_id)
    audit(engine, user, "Xóa bộ sưu tập", row["name"])
    return Response(status_code=204)


@router.put("/{collection_id}/books/{book_id}", status_code=204)
def add_book(collection_id: int, book_id: int, user: User = Depends(current_user)) -> Response:
    """Put a book in the collection. A public collection only takes public books."""
    engine = get_db_engine()
    row = _editable(engine, collection_id, user)
    book = visible_book(engine, book_id, user)
    if row["is_public"] and not book.is_public:
        raise HTTPException(400, "A public collection only takes public books.")
    SqlCollectionRepository(engine).add_book(collection_id, book_id)
    audit(engine, user, "Thêm sách vào bộ sưu tập", f"{row['name']}: {book.title}")
    return Response(status_code=204)


@router.delete("/{collection_id}/books/{book_id}", status_code=204)
def remove_book(collection_id: int, book_id: int, user: User = Depends(current_user)) -> Response:
    engine = get_db_engine()
    row = _editable(engine, collection_id, user)
    SqlCollectionRepository(engine).remove_book(collection_id, book_id)
    audit(engine, user, "Bỏ sách khỏi bộ sưu tập", f"{row['name']} (sách #{book_id})")
    return Response(status_code=204)
