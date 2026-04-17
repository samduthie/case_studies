"""Case studies plugin backend entrypoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.auth import get_current_admin
from backend.database import get_db
from backend.models import CaseStudy, Solution
from backend.schemas.case_studies import (
    CaseStudyCreate,
    CaseStudyResponse,
    CaseStudySolutionAttach,
    SolutionCreate,
    SolutionResponse,
)
from backend.schemas.case_study_files import (
    CaseFileContentResponse,
    CaseFileCreate,
    CaseFileResponse,
)
from backend.services.case_studies import (
    attach_solution_to_case_study,
    create_case_study,
    create_solution,
    get_case_study_by_slug,
    list_case_studies,
    list_solutions,
)
from backend.services.case_study_files import (
    create_case_file,
    ensure_bootstrapped_from_imports,
    get_case_file,
    list_case_files,
)
from backend.services.case_studies_seed import ensure_default_case_studies_seeded

router = APIRouter(prefix="/case-studies", tags=["plugin-case-studies"])


@router.get("/files", response_model=list[CaseFileResponse])
def list_case_file_records():
    ensure_bootstrapped_from_imports()
    return [CaseFileResponse(**row) for row in list_case_files()]


@router.get("/files/{slug}", response_model=CaseFileContentResponse)
def get_case_file_record(slug: str):
    ensure_bootstrapped_from_imports()
    try:
        html = get_case_file(slug)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Case file not found")
    return CaseFileContentResponse(slug=slug, html=html)


@router.post("/files", response_model=CaseFileResponse, status_code=201)
def create_case_file_record(
    body: CaseFileCreate,
    _admin=Depends(get_current_admin),
):
    ensure_bootstrapped_from_imports()
    try:
        created = create_case_file(
            title=body.title,
            slug=body.slug,
            case_type=body.type,
            body_html=body.body_html,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return CaseFileResponse(**created)


def _to_case_study_response(row: CaseStudy) -> CaseStudyResponse:
    ordered_links = sorted(
        row.case_study_solutions, key=lambda link: (link.ordering, link.created_at)
    )
    return CaseStudyResponse(
        id=row.id,
        slug=row.slug,
        title=row.title,
        summary=row.summary,
        problem=row.problem,
        outcome=row.outcome,
        industry=row.industry,
        status=row.status,
        created_at=row.created_at,
        updated_at=row.updated_at,
        solutions=[SolutionResponse.model_validate(link.solution) for link in ordered_links],
    )


@router.get("/case-studies", response_model=list[CaseStudyResponse])
def list_case_study_records(db: Session = Depends(get_db)):
    ensure_default_case_studies_seeded(db)
    return [_to_case_study_response(row) for row in list_case_studies(db)]


@router.get("/case-studies/{slug}", response_model=CaseStudyResponse)
def get_case_study_record(slug: str, db: Session = Depends(get_db)):
    row = get_case_study_by_slug(db, slug)
    if row is None:
        raise HTTPException(status_code=404, detail="Case study not found")
    return _to_case_study_response(row)


@router.get("/solutions", response_model=list[SolutionResponse])
def list_solution_records(db: Session = Depends(get_db)):
    ensure_default_case_studies_seeded(db)
    return [SolutionResponse.model_validate(row) for row in list_solutions(db)]


@router.post("/case-studies", response_model=CaseStudyResponse, status_code=201)
def create_case_study_record(
    body: CaseStudyCreate,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    if get_case_study_by_slug(db, body.slug):
        raise HTTPException(status_code=409, detail="Case study slug already exists")
    created = create_case_study(db, body.model_dump())
    return _to_case_study_response(created)


@router.post("/solutions", response_model=SolutionResponse, status_code=201)
def create_solution_record(
    body: SolutionCreate,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    existing = db.query(Solution).filter(Solution.slug == body.slug).first()
    if existing:
        raise HTTPException(status_code=409, detail="Solution slug already exists")
    return SolutionResponse.model_validate(create_solution(db, body.model_dump()))


@router.post("/case-studies/{case_study_id}/solutions", response_model=CaseStudyResponse)
def attach_solution_record(
    case_study_id: str,
    body: CaseStudySolutionAttach,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    case_study = db.get(CaseStudy, case_study_id)
    if case_study is None:
        raise HTTPException(status_code=404, detail="Case study not found")
    solution = db.get(Solution, body.solution_id)
    if solution is None:
        raise HTTPException(status_code=404, detail="Solution not found")
    attach_solution_to_case_study(
        db,
        case_study_id=case_study_id,
        solution_id=body.solution_id,
        ordering=body.ordering,
        notes=body.notes,
    )
    refreshed = db.get(CaseStudy, case_study_id)
    assert refreshed is not None
    db.refresh(refreshed)
    return _to_case_study_response(refreshed)
