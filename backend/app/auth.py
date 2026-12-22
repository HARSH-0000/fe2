"""
Authentication (who are you) and authorization (what are you allowed to
touch) are kept as two separate, explicit layers here on purpose - the
task calls out "Authentication != Authorization" as exactly the
distinction it wants to see understood.

- Authentication: verify_password() + create_access_token() prove the
  user is who they say they are and hand them a signed JWT.
- Authorization: get_current_user() decodes that JWT on every request
  and require_role() gates specific routes by role. Neither of these
  by itself decides *which rows* a user can see - that's tenant
  isolation, handled in crud.py by scoping every query to
  current_user.firm_id.
"""
import datetime as dt
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from . import models
from .database import get_db

# In a real deployment this secret would come from an environment
# variable / secrets manager, never be hardcoded, and tokens would be
# short-lived with a refresh flow. Both are explicitly out of scope
# here ("production-level authentication" is on the not-needed list) -
# flagged clearly rather than silently pretended away.
SECRET_KEY = "dev-only-secret-do-not-use-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 8

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)


def create_access_token(*, user_id: int, firm_id: int, role: str) -> str:
    expire = dt.datetime.utcnow() + dt.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": str(user_id), "firm_id": firm_id, "role": role, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> models.User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: Optional[str] = payload.get("sub")
        if user_id is None:
            raise credentials_error
    except JWTError:
        raise credentials_error

    user = db.query(models.User).filter(models.User.id == int(user_id)).first()
    if user is None:
        raise credentials_error
    return user


def require_role(*allowed: models.Role):
    """
    Route-level authorization gate. Usage:
        Depends(require_role(Role.reviewer, Role.admin))
    """
    def checker(user: models.User = Depends(get_current_user)) -> models.User:
        if user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role.value}' is not permitted to perform this action.",
            )
        return user
    return checker
