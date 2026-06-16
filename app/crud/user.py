from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.user import User
from app.schemas.user import UserCreate
from app.core.security import get_password_hash


async def create_user(db: AsyncSession, user_data: UserCreate) -> User:
    # 1. Хешируем пароль
    hashed_password = get_password_hash(user_data.password)
    
    # 2. Создаем объект модели
    db_user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name,
        role="buyer"
    )
    
    # 3. Добавляем в сессию
    db.add(db_user)
    
    # 4. Делаем flush, чтобы получить ID пользователя (если он автоинкрементный или UUID генерируется на стороне БД)
    await db.flush()
    
    # 5. Обновляем объект из БД, чтобы получить все дефолтные значения (например, created_at)
    await db.refresh(db_user)
    
    return db_user


async def get_user_by_email(db: AsyncSession, email: str):
    result = await db.execute(select(User).where(User.email == email))
    return result.scalars().first()
