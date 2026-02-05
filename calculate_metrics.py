import pandas as pd
import numpy as np
import sqlite3
import os

def calculate_all_metrics():
    users_df = pd.read_csv('data/users.csv')
    events_df = pd.read_csv('data/events.csv')
    
    events_df['event_timestamp'] = pd.to_datetime(events_df['event_timestamp'])
    users_df['registration_date'] = pd.to_datetime(users_df['registration_date'])
    
    events_df['date'] = events_df['event_timestamp'].dt.date
    events_df['month'] = events_df['event_timestamp'].dt.strftime('%Y-%m')
    
    dau = events_df.groupby('date')['user_id'].nunique().reset_index()
    dau.columns = ['date', 'dau']
    
    mau = events_df.groupby('month')['user_id'].nunique().reset_index()
    mau.columns = ['month', 'mau']
    
    dau['month'] = pd.to_datetime(dau['date']).dt.strftime('%Y-%m')
    stickiness = dau.merge(mau, on='month')
    stickiness['stickiness_%'] = (stickiness['dau'] / stickiness['mau'] * 100).round(2)
    
    funnel = events_df.groupby('event_type')['user_id'].nunique().reset_index()
    funnel.columns = ['event_type', 'unique_users']
    
    event_order = ['view', 'click', 'contact', 'purchase']
    funnel_pivot = funnel.set_index('event_type').reindex(event_order).reset_index()
    funnel_pivot['unique_users'] = funnel_pivot['unique_users'].fillna(0).astype(int)
    
    conversion_rates = []
    for i in range(1, len(funnel_pivot)):
        current = funnel_pivot.loc[i, 'event_type']
        previous = funnel_pivot.loc[i-1, 'event_type']
        current_users = funnel_pivot.loc[i, 'unique_users']
        previous_users = funnel_pivot.loc[i-1, 'unique_users']
        
        if previous_users > 0:
            rate = (current_users / previous_users * 100)
            conversion_rates.append({
                'from': previous,
                'to': current,
                'conversion_rate_%': round(rate, 2)
            })
    
    conversion_df = pd.DataFrame(conversion_rates)
    
    events_df['weekday'] = events_df['event_timestamp'].dt.day_name()
    weekday_activity = events_df.groupby('weekday')['user_id'].nunique().reset_index()
    weekday_activity.columns = ['weekday', 'unique_users']
    
    merged = events_df.merge(users_df[['user_id', 'user_segment']], on='user_id', how='left')
    segment_activity = merged.groupby(['date', 'user_segment'])['user_id'].nunique().reset_index()
    segment_activity = segment_activity.pivot_table(
        index='date', 
        columns='user_segment', 
        values='user_id'
    ).fillna(0).reset_index()
    
    dau.to_csv('data/metrics_dau.csv', index=False)
    mau.to_csv('data/metrics_mau.csv', index=False)
    stickiness.to_csv('data/metrics_stickiness.csv', index=False)
    funnel.to_csv('data/metrics_funnel.csv', index=False)
    conversion_df.to_csv('data/metrics_conversion_rates.csv', index=False)
    weekday_activity.to_csv('data/metrics_weekday_activity.csv', index=False)
    segment_activity.to_csv('data/metrics_segment_activity.csv', index=False)
    
    return True

def create_sqlite_database():
    conn = sqlite3.connect('data/avito_metrics.db')
    
    files = [
        ('users', 'data/users.csv'),
        ('events', 'data/events.csv'),
        ('dau', 'data/metrics_dau.csv'),
        ('mau', 'data/metrics_mau.csv'),
        ('stickiness', 'data/metrics_stickiness.csv'),
        ('funnel', 'data/metrics_funnel.csv'),
        ('conversion_rates', 'data/metrics_conversion_rates.csv'),
        ('weekday_activity', 'data/metrics_weekday_activity.csv'),
        ('segment_activity', 'data/metrics_segment_activity.csv')
    ]
    
    for table_name, file_path in files:
        if os.path.exists(file_path):
            df = pd.read_csv(file_path)
            df.to_sql(table_name, conn, if_exists='replace', index=False)
    
    try:
        conn.execute('''
        CREATE VIEW IF NOT EXISTS view_dau AS
        SELECT date, dau FROM dau ORDER BY date
        ''')
        
        conn.execute('''
        CREATE VIEW IF NOT EXISTS view_funnel AS
        SELECT 
            event_type,
            unique_users,
            ROUND(unique_users * 100.0 / (SELECT unique_users FROM funnel WHERE event_type = 'view'), 2) as conversion_from_view
        FROM funnel
        WHERE event_type IN ('view', 'click', 'contact', 'purchase')
        ORDER BY 
            CASE event_type 
                WHEN 'view' THEN 1 
                WHEN 'click' THEN 2 
                WHEN 'contact' THEN 3 
                WHEN 'purchase' THEN 4 
            END
        ''')
        
        conn.execute('''
        CREATE VIEW IF NOT EXISTS view_stickiness AS
        SELECT 
            month,
            AVG(stickiness_%) as avg_stickiness
        FROM stickiness
        GROUP BY month
        ORDER BY month
        ''')
        
        conn.execute('''
        CREATE VIEW IF NOT EXISTS view_conversions AS
        SELECT * FROM conversion_rates
        ''')
        
        conn.execute('''
        CREATE VIEW IF NOT EXISTS view_weekday_activity AS
        SELECT * FROM weekday_activity
        ORDER BY 
            CASE weekday
                WHEN 'Monday' THEN 1
                WHEN 'Tuesday' THEN 2
                WHEN 'Wednesday' THEN 3
                WHEN 'Thursday' THEN 4
                WHEN 'Friday' THEN 5
                WHEN 'Saturday' THEN 6
                WHEN 'Sunday' THEN 7
            END
        ''')
        
        conn.commit()
        
    except Exception:
        try:
            conn.execute('CREATE TABLE IF NOT EXISTS agg_dau AS SELECT * FROM dau')
            
            conn.execute('''
            CREATE TABLE IF NOT EXISTS agg_funnel AS
            SELECT 
                f.event_type,
                f.unique_users,
                ROUND(f.unique_users * 100.0 / v.unique_users, 2) as conversion_from_view
            FROM funnel f
            CROSS JOIN (SELECT unique_users FROM funnel WHERE event_type = 'view') v
            WHERE f.event_type IN ('view', 'click', 'contact', 'purchase')
            ''')
            
            conn.commit()
            
        except Exception:
            pass
    
    finally:
        conn.close()
    
    return True

if __name__ == "__main__":
    try:
        success = calculate_all_metrics()
        
        if success:
            create_sqlite_database()
            
    except FileNotFoundError:
        pass
    except Exception:
        pass