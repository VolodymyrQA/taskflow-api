from datetime import date

from fastapi import APIRouter, Response, status
from sqlalchemy import func, select

from app.deps import CurrentUser, DbSession, OwnedProject
from app.models import Project, Task, TaskStatus
from app.schemas import ProjectCreate, ProjectRead, ProjectStats, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, db: DbSession, user: CurrentUser) -> Project:
    project = Project(**payload.model_dump(), owner_id=user.id)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("", response_model=list[ProjectRead])
def list_projects(db: DbSession, user: CurrentUser) -> list[Project]:
    stmt = select(Project).where(Project.owner_id == user.id).order_by(Project.created_at.desc())
    return list(db.scalars(stmt))


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project: OwnedProject) -> Project:
    return project


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(payload: ProjectUpdate, project: OwnedProject, db: DbSession) -> Project:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project: OwnedProject, db: DbSession) -> Response:
    db.delete(project)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{project_id}/stats", response_model=ProjectStats)
def project_stats(project: OwnedProject, db: DbSession) -> ProjectStats:
    rows = db.execute(
        select(Task.status, func.count()).where(Task.project_id == project.id).group_by(Task.status)
    ).all()
    by_status = {s: 0 for s in TaskStatus}
    for task_status, count in rows:
        by_status[TaskStatus(task_status)] = count

    overdue = db.scalar(
        select(func.count())
        .select_from(Task)
        .where(
            Task.project_id == project.id,
            Task.due_date.is_not(None),
            Task.due_date < date.today(),
            Task.status != TaskStatus.DONE,
        )
    )
    total = sum(by_status.values())
    completion = by_status[TaskStatus.DONE] / total if total else 0.0
    return ProjectStats(
        total=total,
        by_status=by_status,
        overdue=overdue or 0,
        completion_rate=round(completion, 4),
    )
