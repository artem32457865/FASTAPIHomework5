from fastapi import FastAPI, HTTPException
import requests
import concurrent.futures
import time
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

app = FastAPI(title="User Dashboard Aggregator")

# Базові URL API
BASE_URL = "https://jsonplaceholder.typicode.com"

# Моделі для відповіді
class UserStatsResponse(BaseModel):
    user_id: int
    execution_time: float
    user_profile: Optional[Dict[str, Any]] = None
    posts: Optional[List[Dict[str, Any]]] = None
    albums: Optional[List[Dict[str, Any]]] = None
    photos: Optional[List[Dict[str, Any]]] = None
    statistics: Dict[str, int]

def fetch_user_profile(user_id: int) -> Optional[Dict[str, Any]]:
    """Отримати профіль користувача"""
    try:
        response = requests.get(f"{BASE_URL}/users/{user_id}", timeout=10)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        return None

def fetch_user_posts(user_id: int) -> Optional[List[Dict[str, Any]]]:
    """Отримати пости користувача"""
    try:
        response = requests.get(f"{BASE_URL}/users/{user_id}/posts", timeout=10)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        return None

def fetch_user_albums(user_id: int) -> Optional[List[Dict[str, Any]]]:
    """Отримати альбоми користувача"""
    try:
        response = requests.get(f"{BASE_URL}/users/{user_id}/albums", timeout=10)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        return None

def fetch_user_photos(user_id: int) -> Optional[List[Dict[str, Any]]]:
    """Отримати фотографії користувача (обмежено 10)"""
    try:
        response = requests.get(f"{BASE_URL}/photos?userId={user_id}&_limit=10", timeout=10)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        return None

@app.get("/user-dashboard/{user_id}", response_model=UserStatsResponse)
async def get_user_dashboard(user_id: int):
    """
    Отримати агреговані дані користувача з різних API джерел
    
    - **user_id**: ID користувача для отримання даних
    """
    start_time = time.time()
    
    # Виконуємо всі запити паралельно
    with concurrent.futures.ThreadPoolExecutor() as executor:
        future_profile = executor.submit(fetch_user_profile, user_id)
        future_posts = executor.submit(fetch_user_posts, user_id)
        future_albums = executor.submit(fetch_user_albums, user_id)
        future_photos = executor.submit(fetch_user_photos, user_id)
        
        # Очікуємо завершення всіх запитів
        user_profile = future_profile.result()
        posts = future_posts.result()
        albums = future_albums.result()
        photos = future_photos.result()
    
    execution_time = time.time() - start_time
    
    # Розраховуємо статистику
    statistics = {
        "posts_count": len(posts) if posts else 0,
        "albums_count": len(albums) if albums else 0,
        "photos_count": len(photos) if photos else 0
    }
    
    # Перевіряємо, чи є хоча б якісь дані
    if not any([user_profile, posts, albums, photos]):
        raise HTTPException(
            status_code=404, 
            detail=f"Дані для користувача {user_id} не знайдено або API недоступні"
        )
    
    return UserStatsResponse(
        user_id=user_id,
        execution_time=round(execution_time, 3),
        user_profile=user_profile,
        posts=posts,
        albums=albums,
        photos=photos,
        statistics=statistics
    )

@app.get("/")
async def root():
    """Кореневий ендпоінт з інформацією про API"""
    return {
        "message": "User Dashboard Aggregator API",
        "endpoints": {
            "user_dashboard": "/user-dashboard/{user_id}",
            "docs": "/docs"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)