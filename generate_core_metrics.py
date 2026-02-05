import pandas as pd     
import numpy as np       
from datetime import datetime, timedelta  
import uuid 
import os

def generate_users(n=10000):
    cities = ['Москва', 'СПб', 'Новосибирск', 'Екатеринбург', 'Казань', 'Другие']
    city_probs = [0.3, 0.2, 0.1, 0.1, 0.1, 0.2]  
    devices = ['mobile', 'desktop', 'tablet']
    device_probs = [0.7, 0.25, 0.05]  
    segments = ['new', 'active', 'churned']
    segment_probs = [0.1, 0.8, 0.1]  
    users = []  
    start_date = datetime(2025, 1, 1)
    for user_id in range(1, n + 1):
        days_ago = np.random.randint(0, 365)  
        reg_date = start_date + timedelta(days=days_ago)
        
        user = {
            'user_id': user_id,
            'city': np.random.choice(cities, p=city_probs),
            'registration_date': reg_date.date(),
            'device_type': np.random.choice(devices, p=device_probs),
            'user_segment': np.random.choice(segments, p=segment_probs)
        }
        users.append(user)  
    
    return pd.DataFrame(users)

def generate_events(users_df, days=90, events_per_day=5000):
    
    events = []
    event_types = ['view', 'click', 'contact', 'purchase']
    
    funnel_probs = [1.0, 0.15, 0.4, 0.2]
   
    end_date = datetime(2026, 2, 5)  
    start_date = end_date - timedelta(days=days)
    
    min_date = datetime(2025, 1, 1)
    if start_date < min_date:
        start_date = min_date
        days = (end_date - start_date).days
    
    date_range = pd.date_range(start_date, end_date, freq='D')
    
    event_id = 1
    
    for date in date_range:
       
        daily_active_users = min(events_per_day // 8, len(users_df))
        
        today_users = np.random.choice(
            users_df['user_id'].values,
            size=daily_active_users,
            replace=False
        )
        
        for user_id in today_users:
            session_id = str(uuid.uuid4())[:8]
            
            hour = np.random.randint(9, 21)  
            minute = np.random.randint(0, 60)
            session_start = date + timedelta(hours=hour, minutes=minute)
            
            events.append({
                'event_id': event_id,
                'user_id': user_id,
                'event_type': 'view',
                'event_timestamp': session_start,
                'session_id': session_id
            })
            event_id += 1
            
            if np.random.random() < funnel_probs[1]:
                events.append({
                    'event_id': event_id,
                    'user_id': user_id,
                    'event_type': 'click',
                    'event_timestamp': session_start + timedelta(minutes=2),
                    'session_id': session_id
                })
                event_id += 1
                
                if np.random.random() < funnel_probs[2]:
                    events.append({
                        'event_id': event_id,
                        'user_id': user_id,
                        'event_type': 'contact',
                        'event_timestamp': session_start + timedelta(minutes=4),
                        'session_id': session_id
                    })
                    event_id += 1
                    
                    if np.random.random() < funnel_probs[3]:
                        events.append({
                            'event_id': event_id,
                            'user_id': user_id,
                            'event_type': 'purchase',
                            'event_timestamp': session_start + timedelta(minutes=6),
                            'session_id': session_id
                        })
                        event_id += 1
    
    return pd.DataFrame(events)

if __name__ == "__main__":
    data_dir = 'data'
    if os.path.exists(data_dir):
        for file in os.listdir(data_dir):
            if file.endswith('.csv'):
                os.remove(os.path.join(data_dir, file))
    
    users_df = generate_users(10000)
    events_df = generate_events(users_df, days=90, events_per_day=5000)
    
    if not os.path.exists('data'):
        os.makedirs('data')

    users_df.to_csv('data/users.csv', index=False)
    events_df.to_csv('data/events.csv', index=False)