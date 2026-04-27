import json
import os
from datetime import datetime

DB_FILE = "bazaturbo.txt"

def load_data():
    if not os.path.exists(DB_FILE):
        return {
            "users": {},
            "withdrawals": {},
            "checks": {},
            "rekvizity_15k": "Карты 1к-15к по запросу"
        }
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_user(user_id):
    data = load_data()
    return data["users"].get(str(user_id))

def create_user(user_id, username, fake_name=None):
    data = load_data()
    user_id_str = str(user_id)
    
    if user_id_str not in data["users"]:
        data["users"][user_id_str] = {
            "user_id": user_id,
            "username": username or f"user_{user_id}",
            "fake_name": fake_name or f"Worker {user_id}",
            "balance": 0,
            "frozen": 0,
            "total_profits": 0,
            "month_profits": 0,
            "day_profits": 0,
            "all_time_withdrawn": 0,
            "anonymous": False,
            "is_blocked": False,
            "is_approved": False,
            "questions_answers": {},
            "last_profit_date": None,
            "total_profits_count": 0,
            "profits_history": [],
            "withdrawals_history": [],
            "registered_at": datetime.now().isoformat()
        }
        save_data(data)
    return data["users"][user_id_str]

def update_user(user_id, **kwargs):
    data = load_data()
    user_id_str = str(user_id)
    if user_id_str in data["users"]:
        for key, value in kwargs.items():
            data["users"][user_id_str][key] = value
        save_data(data)
    return data["users"].get(user_id_str)

def add_profit(user_id, amount, commission_percent, service="Прямик💳"):
    """Добавить профит пользователю"""
    data = load_data()
    user_id_str = str(user_id)
    user = data["users"].get(user_id_str)
    
    if not user:
        print(f"DEBUG: Пользователь {user_id} не найден!")
        return None
    
    worker_share = amount * (1 - commission_percent / 100)
    now = datetime.now()
    profit_record = {
        "amount": amount,
        "worker_share": worker_share,
        "commission": commission_percent,
        "service": service,
        "date": now.isoformat(),
        "date_str": now.strftime("%d.%m.%Y %H:%M")
    }
    
    user["profits_history"].append(profit_record)
    user["balance"] += worker_share
    user["total_profits"] += worker_share
    user["total_profits_count"] += 1
    
    # Обновляем дневную статистику
    today = now.date()
    if user.get("last_profit_date"):
        last_date = datetime.fromisoformat(user["last_profit_date"]).date() if user["last_profit_date"] else None
        if last_date == today:
            user["day_profits"] += worker_share
        else:
            user["day_profits"] = worker_share
    else:
        user["day_profits"] = worker_share
    
    user["month_profits"] += worker_share
    user["last_profit_date"] = now.isoformat()
    
    save_data(data)
    print(f"DEBUG: Профит выдан! Сумма: {amount}, Доля: {worker_share}")
    return profit_record

def add_withdrawal_request(user_id, amount):
    data = load_data()
    user_id_str = str(user_id)
    user = data["users"].get(user_id_str)
    
    if user and user["balance"] >= amount >= 1000:
        user["balance"] -= amount
        user["frozen"] += amount
        save_data(data)
        return True
    return False

def complete_withdrawal(user_id, amount, check_link):
    data = load_data()
    user_id_str = str(user_id)
    user = data["users"].get(user_id_str)
    
    if user and user["frozen"] >= amount:
        user["frozen"] -= amount
        user["all_time_withdrawn"] += amount
        user["withdrawals_history"].append({
            "amount": amount,
            "date": datetime.now().isoformat(),
            "date_str": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "check_link": check_link
        })
        save_data(data)
        return True
    return False

def add_check(user_id, amount, card_number, check_photo_id):
    data = load_data()
    check_id = str(int(datetime.now().timestamp()))
    data["checks"][check_id] = {
        "user_id": user_id,
        "amount": amount,
        "card_number": card_number,
        "photo_id": check_photo_id,
        "status": "pending",
        "date": datetime.now().isoformat()
    }
    save_data(data)
    return check_id

def get_check(check_id):
    data = load_data()
    return data["checks"].get(str(check_id))

def approve_check(check_id, commission_percent):
    """Одобрить чек и выдать профит"""
    data = load_data()
    check = data["checks"].get(str(check_id))
    if check and check["status"] == "pending":
        user_id = check["user_id"]
        amount = check["amount"]
        # Выдаем профит
        profit = add_profit(user_id, amount, commission_percent)
        if profit:
            check["status"] = "approved"
            save_data(data)
            return True
    return False

def reject_check(check_id):
    data = load_data()
    check = data["checks"].get(str(check_id))
    if check:
        check["status"] = "rejected"
        save_data(data)
        return True
    return False

def get_top_users(period="all_time", limit=10):
    data = load_data()
    users = []
    
    for uid, user in data["users"].items():
        if user.get("is_approved") and not user.get("is_blocked"):
            if period == "all_time":
                profit_value = user.get("total_profits", 0)
            elif period == "day":
                profit_value = user.get("day_profits", 0)
            elif period == "month":
                profit_value = user.get("month_profits", 0)
            else:
                profit_value = 0
            
            users.append({
                "user_id": uid,
                "fake_name": user.get("fake_name", f"Worker {uid}"),
                "username": user.get("username"),
                "profit": profit_value,
                "profits_count": user.get("total_profits_count", 0)
            })
    
    users.sort(key=lambda x: x["profit"], reverse=True)
    return users[:limit]

def get_total_cash():
    data = load_data()
    total = 0
    for user in data["users"].values():
        total += user.get("total_profits", 0)
    return total

def get_rekvizity_15k():
    data = load_data()
    return data.get("rekvizity_15k", "Карты 1к-15к по запросу")

def set_rekvizity_15k(text):
    data = load_data()
    data["rekvizity_15k"] = text
    save_data(data)

def get_all_users():
    data = load_data()
    return data["users"]

def get_stats():
    data = load_data()
    total_users = 0
    today_users = 0
    today = datetime.now().date()
    
    for user in data["users"].values():
        if user.get("is_approved") and not user.get("is_blocked"):
            total_users += 1
            last_profit = user.get("last_profit_date")
            if last_profit:
                last_date = datetime.fromisoformat(last_profit).date()
                if last_date == today:
                    today_users += 1
    
    return total_users, today_users

def get_team_stats():
    """Получить статистику команды (упрощенная версия)"""
    try:
        data = load_data()
        
        total_workers = 0
        total_cash_day = 0
        total_cash_month = 0
        total_cash_all = 0
        
        for user in data["users"].values():
            if user.get("is_approved") and not user.get("is_blocked"):
                total_workers += 1
                total_cash_all += user.get("total_profits", 0)
                total_cash_month += user.get("month_profits", 0)
                total_cash_day += user.get("day_profits", 0)
        
        return {
            "workers": total_workers,
            "cash_day": total_cash_day,
            "cash_month": total_cash_month,
            "cash_all": total_cash_all
        }
    except Exception as e:
        print(f"Ошибка в get_team_stats: {e}")
        return {
            "workers": 0,
            "cash_day": 0,
            "cash_month": 0,
            "cash_all": 0
        }