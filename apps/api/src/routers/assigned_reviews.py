"""AD1: personal review observations, with administrator assignment/inspection only."""

import uuid

from fastapi import APIRouter, HTTPException

from src.auth import AdminUser, CurrentUser, SignedInUser
from src.clock import utcnow
from src.config import settings
from src.routers.movies import Database, TmdbClient
from src.schemas.assigned_reviews import (
    AnswerReview,
    AssignedReviewResponse,
    AssignReview,
    CloseReview,
    ReassignReview,
    ReviewProposal,
    WantProposal,
)
from src.services import assigned_reviews as reviews
from src.services import diary_questions as diary
from src.services.audiences import keeps_the_shelves, shelf_keepers

router = APIRouter(prefix="/api/v1/needs-you/reviews", tags=["needs-you"])


async def _shared_with(db: Database, user: CurrentUser) -> list[uuid.UUID]:
    """AE8 (#355): a shelf keeper reads every keeper's reviews; anyone else, their own."""
    return [k.id for k in await shelf_keepers(db)] if keeps_the_shelves(user) else []


@router.get("", response_model=list[AssignedReviewResponse])
async def list_reviews(
    user: CurrentUser, db: Database, allAssignees: bool = False
) -> list[AssignedReviewResponse]:
    return await reviews.list_reviews(
        db, user, all_assignees=allAssignees, shared_with=await _shared_with(db, user)
    )


@router.get("/proposals", response_model=list[ReviewProposal])
async def proposals(_user: AdminUser, db: Database) -> list[ReviewProposal]:
    return await reviews.proposals(db)


@router.get("/want-proposals", response_model=list[WantProposal])
async def want_proposals(_user: AdminUser, db: Database) -> list[WantProposal]:
    """AG5: wants whose shop listings name another film's year, to ask which film."""
    return await reviews.want_proposals(db)


@router.post("", response_model=AssignedReviewResponse)
async def assign(payload: AssignReview, user: AdminUser, db: Database) -> AssignedReviewResponse:
    row = await reviews.assign(db, payload, user)
    await db.commit()
    return await reviews.describe(db, row, user)


@router.get("/{review_id}", response_model=AssignedReviewResponse)
async def detail(review_id: uuid.UUID, user: CurrentUser, db: Database) -> AssignedReviewResponse:
    row = await reviews.review_for(db, review_id, user, shared_with=await _shared_with(db, user))
    return await reviews.describe(db, row, user)


@router.post("/{review_id}/answer", response_model=AssignedReviewResponse)
async def answer(
    review_id: uuid.UUID, payload: AnswerReview, user: SignedInUser, db: Database, tmdb: TmdbClient
) -> AssignedReviewResponse:
    """Record the assigned person's answer. AI3 (#406): a diary question's film is also written,
    the watch or its move, in the same commit as the answer and its audit row."""
    row = await reviews.review_for(db, review_id, user, lock=True)
    # Administrator inspection is not permission to answer on another person's behalf.
    if row.assigned_to != user.id:
        raise HTTPException(403, "Only the assigned person can answer this review")
    if row.closed_at_utc is not None:
        # AH2 (#401): a closed question takes no answer until the admin reopens it.
        raise HTTPException(409, "This question was closed. Ask the admin to reopen it.")
    choices = {value for value, _label in reviews.wording_of(row)[3]} | {"unsure"}
    if payload.answer not in choices:
        raise HTTPException(422, "Choose an answer offered by this review")
    if row.answer == payload.answer and payload.revision in (row.revision, row.revision - 1):
        return await reviews.describe(db, row, user)
    if payload.revision != row.revision:
        raise HTTPException(409, "This review changed. Re-open it before answering.")
    current, resolved = await reviews.row_context(db, row, lock=True)
    if resolved or diary.settled_by_answer(row) or current != row.snapshot:
        raise reviews._conflict()
    written: dict[str, object] = {}
    if row.kind in diary.DIARY_KINDS and payload.answer in diary.FILM_CHOICES:
        written = await diary.record(
            db, row, payload.answer, tmdb if settings.tmdb_read_token else None
        )
    before = row.answer
    row.answer = payload.answer
    row.answered_at_utc = utcnow()
    row.revision += 1
    reviews.audit(
        db,
        row,
        user,
        {"answer": {"from": before, "to": row.answer}, "revision": row.revision, **written},
    )
    await db.commit()
    return await reviews.describe(db, row, user)


@router.patch("/{review_id}/assignee", response_model=AssignedReviewResponse)
async def reassign(
    review_id: uuid.UUID, payload: ReassignReview, user: AdminUser, db: Database
) -> AssignedReviewResponse:
    row = await reviews.review_for(db, review_id, user, lock=True)
    if payload.assignedTo == row.assigned_to and payload.revision in (
        row.revision,
        row.revision - 1,
    ):
        return await reviews.describe(db, row, user)
    if row.kind in diary.DIARY_KINDS:
        # AI3 (#406): a diary line is its own person's, and its tap records their watch.
        raise HTTPException(422, "A diary question stays with the person whose diary it is.")
    if payload.revision != row.revision:
        raise HTTPException(409, "This review changed. Re-open it before reassigning.")
    await reviews.active_person(db, payload.assignedTo)
    before = row.assigned_to
    old_answer = row.answer
    row.assigned_to = payload.assignedTo
    row.answer = None
    row.answered_at_utc = None
    row.revision += 1
    reviews.audit(
        db,
        row,
        user,
        {
            "assignedTo": {"from": str(before), "to": str(row.assigned_to)},
            "previousAnswer": old_answer,
            "revision": row.revision,
        },
    )
    await db.commit()
    return await reviews.describe(db, row, user)


@router.post("/{review_id}/close", response_model=AssignedReviewResponse)
async def close(
    review_id: uuid.UUID, payload: CloseReview, user: AdminUser, db: Database
) -> AssignedReviewResponse:
    """AH2 (#401): the admin closes an answered or changed question. It leaves both people's
    Needs you and stays on record, to be reopened. Closing twice is the same as once."""
    row = await reviews.review_for(db, review_id, user, lock=True)
    if row.closed_at_utc is None and payload.revision != row.revision:
        raise HTTPException(409, "This question changed. Re-open it before closing it.")
    await reviews.close(db, row, user)
    await db.commit()
    return await reviews.describe(db, row, user)


@router.post("/{review_id}/reopen", response_model=AssignedReviewResponse)
async def reopen(
    review_id: uuid.UUID, payload: CloseReview, user: AdminUser, db: Database
) -> AssignedReviewResponse:
    """AH2 (#401): the admin reopens a closed question, which reads as it did before."""
    row = await reviews.review_for(db, review_id, user, lock=True)
    if row.closed_at_utc is not None and payload.revision != row.revision:
        raise HTTPException(409, "This question changed. Re-open it before reopening it.")
    await reviews.reopen(db, row, user)
    await db.commit()
    return await reviews.describe(db, row, user)
