import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import json
from datetime import datetime
import os

# Initialize data file
DATA_FILE = 'expense_data.json'
if not os.path.exists(DATA_FILE):
    initial_data = {}
    with open(DATA_FILE, 'w') as f:
        json.dump(initial_data, f)

def load_data():
    with open(DATA_FILE, 'r') as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)

# Categories
CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Other"]

# Page styling
st.set_page_config(page_title="Personal Expense Tracker", layout="wide")
st.markdown("""
    <style>
    .main {padding: 2rem; background-color: #f8f9fa}
    .stButton>button {width: 100%; border-radius: 12px; height: 3em; background: linear-gradient(45deg, #2196F3, #1976D2); color: white; font-weight: 600; border: none; box-shadow: 0 2px 5px rgba(0,0,0,0.2)}
    .stButton>button:hover {background: linear-gradient(45deg, #1976D2, #2196F3)}
    .stTextInput>div>div>input {border-radius: 10px; border: 2px solid #E3E3E3}
    h1 {color: #1565C0; text-align: center; padding: 1rem; font-weight: 800}
    div[data-testid="metric-container"] {background-color: white; padding: 1rem; border-radius: 12px; box-shadow: 0 2px 5px rgba(0,0,0,0.1)}
    </style>
""", unsafe_allow_html=True)

def save_transaction(username, transaction, data):
    date = transaction['date']
    if username not in data:
        data[username] = {
            "password": data[username]["password"],
            "financial_records": {}
        }
    if date not in data[username]["financial_records"]:
        data[username]["financial_records"][date] = []
    
    data[username]["financial_records"][date].append({
        'id': transaction['id'],
        'amount': transaction['amount'],
        'category': transaction['category'],
        'type': transaction['type']
    })
    save_data(data)

def get_user_transactions(username, data):
    transactions = []
    if username in data and "financial_records" in data[username]:
        for date, daily_entries in data[username]["financial_records"].items():
            for entry in daily_entries:
                transactions.append({
                    'id': entry['id'],
                    'date': date,
                    'amount': entry['amount'],
                    'category': entry['category'],
                    'type': entry['type']
                })
    return transactions

def main_app():
    data = load_data()
    
    if 'username' not in st.session_state:
        st.title("Personal Expense Tracker")
        tab1, tab2 = st.tabs(["Login", "Sign Up"])
        
        with tab1:
            username = st.text_input("Username", key="login_user")
            password = st.text_input("Password", type="password", key="login_pass")
            if st.button("Login"):
                if username in data and data[username]["password"] == password:
                    st.session_state.username = username
                    st.rerun()
                else:
                    st.error("Invalid credentials")
        
        with tab2:
            new_user = st.text_input("New Username")
            new_pass = st.text_input("New Password", type="password")
            confirm_pass = st.text_input("Confirm Password", type="password")
            if st.button("Create Account") and new_pass and confirm_pass:
                if new_pass != confirm_pass:
                    st.error("Passwords do not match!")
                elif new_user not in data:
                    data[new_user] = {
                        "password": new_pass,
                        "financial_records": {}
                    }
                    save_data(data)
                    st.success("Account created!")
                else:
                    st.error("Username exists")
        return

    st.title(f"Welcome, {st.session_state.username}!")
    if st.sidebar.button("Logout"):
        del st.session_state.username
        st.rerun()

    tabs = st.tabs(["Add Transaction", "History", "Analytics"])
    
    with tabs[0]:
        type_ = st.selectbox("Type", ["Income", "Expense"])
        amount = st.number_input("Amount", min_value=0.0)
        date = st.date_input("Date")
        category = "Income" if type_ == "Income" else st.selectbox("Category", CATEGORIES)
        if st.button("Save"):
            transaction = {
                'id': len(get_user_transactions(st.session_state.username, data)),
                'amount': amount,
                'date': date.strftime('%Y-%m-%d'),
                'category': category,
                'type': type_.lower()
            }
            save_transaction(st.session_state.username, transaction, data)
            st.success("Transaction saved!")

    user_transactions = get_user_transactions(st.session_state.username, data)
    
    if user_transactions:
        df = pd.DataFrame(user_transactions)
        df['date'] = pd.to_datetime(df['date'])
        df['month'] = df['date'].dt.strftime('%B %Y')
        df['month_sort'] = df['date'].dt.strftime('%Y-%m')

        with tabs[1]:
            income = df[df['type']=='income']['amount'].sum()
            expenses = df[df['type']=='expense']['amount'].sum()
            balance = income - expenses
            
            metric_cols = st.columns([1, 1, 1])
            with metric_cols[0]:
                st.metric("Total Income", f"₹{income:.2f}")
            with metric_cols[1]:
                st.metric("Total Expenses", f"₹{expenses:.2f}")
            with metric_cols[2]:
                st.metric("Net Savings", f"₹{balance:.2f}")

            for month in sorted(df['month_sort'].unique(), reverse=True):
                month_df = df[df['month_sort'] == month]
                month_income = month_df[month_df['type']=='income']['amount'].sum()
                month_expenses = month_df[month_df['type']=='expense']['amount'].sum()
                with st.expander(f"{month_df['month'].iloc[0]} (₹{month_income-month_expenses:.2f})"):
                    for _, row in month_df.iterrows():
                        col1, col2 = st.columns([3,1])
                        col1.write(f"{row['date'].strftime('%Y-%m-%d')} - {row['category']} - ₹{row['amount']}")
                        if col2.button("Delete", key=f"del_{row['id']}"):
                            # Update the data structure for deletion
                            date_str = row['date'].strftime('%Y-%m-%d')
                            data[st.session_state.username]["financial_records"][date_str] = [
                                t for t in data[st.session_state.username]["financial_records"][date_str] 
                                if t['id'] != row['id']
                            ]
                            save_data(data)
                            st.rerun()

        # Analytics tab remains the same as your original code
        with tabs[2]:
            st.subheader("Filter Options")
            col1, col2 = st.columns(2)
            
            with col1:
                start_date = st.date_input("Start Date", min(df['date']))
                end_date = st.date_input("End Date", max(df['date']))
            
            with col2:
                all_categories = ['All'] + list(df[df['type'] == 'expense']['category'].unique())
                selected_category = st.selectbox("Category Filter", all_categories)
            
            mask = (df['date'] >= pd.Timestamp(start_date)) & (df['date'] <= pd.Timestamp(end_date))
            filtered_df = df[mask]
            
            if selected_category != 'All':
                expense_mask = filtered_df['type'] == 'expense'
                filtered_df = pd.concat([
                    filtered_df[~expense_mask],
                    filtered_df[expense_mask & (filtered_df['category'] == selected_category)]
                ])

            filtered_income = filtered_df[filtered_df['type']=='income']['amount'].sum()
            filtered_expenses = filtered_df[filtered_df['type']=='expense']['amount'].sum()
            filtered_balance = filtered_income - filtered_expenses
            
            metric_cols = st.columns([1, 1, 1])
            with metric_cols[0]:
                st.metric("Filtered Income", f"Rs{filtered_income:.2f}", delta=None)
            with metric_cols[1]:
                st.metric("Filtered Expenses", f"Rs{filtered_expenses:.2f}", delta=None)
            with metric_cols[2]:
                st.metric("Filtered Balance", f"Rs{filtered_balance:.2f}", delta=None)
            
            fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18, 6))
            
            expense_by_cat = filtered_df[filtered_df['type']=='expense'].groupby('category')['amount'].sum()
            if not expense_by_cat.empty:
                ax1.pie(expense_by_cat, labels=expense_by_cat.index, autopct='%1.1f%%')
                ax1.set_title('Filtered Expenses by Category')
            
            ax2.bar(['Income', 'Expenses', 'Balance'], 
                   [filtered_income, filtered_expenses, filtered_balance],
                   color=['green', 'red', 'blue'])
            ax2.set_title('Filtered Financial Summary')
            
            monthly_data = filtered_df.groupby('month_sort').agg({
                'amount': lambda x: (x[filtered_df['type'] == 'income']).sum() - 
                                  (x[filtered_df['type'] == 'expense']).sum()
            }).reset_index()
            
            monthly_data = monthly_data.sort_values('month_sort')
            display_months = [pd.to_datetime(m).strftime('%B %Y') for m in monthly_data['month_sort']]
            
            bars = ax3.bar(display_months, monthly_data['amount'])
            ax3.set_title('Monthly Savings Trend')
            ax3.set_xticklabels(display_months, rotation=45)
            
            for bar in bars:
                bar.set_color('red' if bar.get_height() < 0 else 'green')
            
            plt.tight_layout()
            st.pyplot(fig)
            
            st.subheader("Filtered Transactions")
            st.dataframe(
                filtered_df[['date', 'category', 'type', 'amount']]
                .sort_values('date', ascending=False)
                .style.format({'amount': 'Rs{:.2f}'})
            )

if __name__ == "__main__":
    main_app()
