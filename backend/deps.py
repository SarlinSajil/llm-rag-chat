from fastapi import Depends
from sqlmodel import Session
from .database import get_session
from .auth import get_current_user
from .models import User


def get_db(session: Session = Depends(get_session)):
    return session


def get_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user