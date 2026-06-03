from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user
from ...core.exceptions import NotFoundException, ForbiddenException
from .models import Todo
from .schemas import TodoOut, CreateTodoRequest, UpdateTodoRequest

router = APIRouter(tags=["todos"])


@router.get("/todos/my")
def my_todos(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    items = db.query(Todo).filter(
        Todo.assigned_to_id == current_user.id
    ).order_by(Todo.created_at.desc()).all()
    return ApiResponse.ok([TodoOut.model_validate(t) for t in items])


@router.post("/todos")
def create_todo(body: CreateTodoRequest, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    todo = Todo(
        **body.model_dump(),
        user_id=current_user.id,
        created_by_id=current_user.id,
        assigned_to_id=current_user.id,
    )
    db.add(todo)
    db.commit()
    db.refresh(todo)
    return ApiResponse.ok(TodoOut.model_validate(todo), "Todo created")


@router.put("/todos/{todo_id}")
def update_todo(todo_id: str, body: UpdateTodoRequest, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise NotFoundException("Todo")
    if todo.assigned_to_id != current_user.id:
        raise ForbiddenException("Not your todo")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(todo, field, value)
    db.commit()
    db.refresh(todo)
    return ApiResponse.ok(TodoOut.model_validate(todo), "Updated")


@router.patch("/todos/{todo_id}/complete")
def complete_todo(todo_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise NotFoundException("Todo")
    if todo.assigned_to_id != current_user.id:
        raise ForbiddenException("Not your todo")
    todo.status = "completed"
    todo.completed_at = datetime.now(timezone.utc)
    db.commit()
    return ApiResponse.ok(TodoOut.model_validate(todo), "Completed")


@router.delete("/todos/{todo_id}")
def delete_todo(todo_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise NotFoundException("Todo")
    if todo.assigned_to_id != current_user.id:
        raise ForbiddenException("Not your todo")
    db.delete(todo)
    db.commit()
    return ApiResponse.ok(None, "Deleted")
