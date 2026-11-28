import streamlit as st
import gspread
from datetime import datetime
from google.oauth2.service_account import Credentials

st.set_page_config(page_title="MyDuka", page_icon="🛒")

@st.cache_resource
def get_db():
    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=["https://www.googleapis.com/auth/spreadsheets",
                "https://www.googleapis.com/auth/drive"]
    )
    client = gspread.authorize(creds)
    sheet = client.open("MyDuka DB")
    return sheet

def load_users():
    return get_db().worksheet("Users").get_all_records()

def load_products():
    rows = get_db().worksheet("Products").get_all_records()
    d = {}
    for r in rows:
        try:
            d[str(r['name'])] = {'price': int(r['price']), 'stock': int(r['stock'])}
        except:
            pass
    return d

def load_sales():
    return get_db().worksheet("Sales").get_all_records()

def load_debts():
    return get_db().worksheet("Debts").get_all_records()

def logout():
    st.session_state.page = 'login'
    st.session_state.user = ''
    st.session_state.role = ''
    st.rerun()

if 'page' not in st.session_state:
    st.session_state.page = 'setup_check'
if 'user' not in st.session_state:
    st.session_state.user = ''
if 'role' not in st.session_state:
    st.session_state.role = ''

# ---------- 0. SETUP - FIRST TIME ONLY, APP STARTS EMPTY ----------
if st.session_state.page == 'setup_check':
    users = load_users()
    if len(users) == 0:
        st.session_state.page = 'setup'
        st.rerun()
    else:
        st.session_state.page = 'login'
        st.rerun()

if st.session_state.page == 'setup':
    st.title("🛒 Welcome to MyDuka!")
    st.write("This is the first time opening the app. Create the Owner account for this duka.")
    st.info("After this, the app belongs to your duka only. No one else can enter without your password.")
    duka = st.text_input("Duka Name - e.g. Duka la Mama Njoroge")
    u = st.text_input("Create Owner Username - e.g. boss")
    pw1 = st.text_input("Create Password", type="password")
    pw2 = st.text_input("Repeat Password", type="password")
    if st.button("Create My Duka", type="primary"):
        if not duka or not u or not pw1:
            st.error("Fill all fields")
        elif pw1 != pw2:
            st.error("Passwords do not match!")
        elif len(pw1) < 4:
            st.error("Password must be at least 4 characters")
        else:
            get_db().worksheet("Users").append_row([u.strip(), "Owner", pw1])
            st.success(f"Done! Duka '{duka}' created. Now login with Username: {u}")
            st.session_state.page = 'login'
            st.rerun()

# ---------- LOGIN ----------
elif st.session_state.page == 'login':
    st.title("🛒 MyDuka - Login")
    u = st.text_input("Username")
    pw = st.text_input("Password", type="password")
    if st.button("Login", type="primary"):
        if not u or not pw:
            st.error("Enter Username and Password")
        else:
            users = load_users()
            found = None
            for row in users:
                if str(row['username']).strip().lower() == u.strip().lower():
                    found = row
                    break
            if not found:
                st.error("Username not found")
            elif str(found['password']) == pw:
                st.session_state.user = str(found['username'])
                st.session_state.role = str(found['role'])
                st.session_state.page = str(found['role']).lower()
                st.rerun()
            else:
                st.error("Wrong password!")

# ---------- OWNER ----------
elif st.session_state.page == 'owner':
    user = st.session_state.user
    st.title(f"👑 Owner - {user}")
    if st.button("Logout"):
        logout()
    products = load_products()
    sales = load_sales()
    debts = load_debts()
    sh = get_db()

    st.subheader("🔐 Change My Password")
    with st.expander("Click here to change password"):
        old_pw = st.text_input("Old Password", type="password", key="old_pw")
        new_pw1 = st.text_input("New Password", type="password", key="new_pw1")
        new_pw2 = st.text_input("Repeat New Password", type="password", key="new_pw2")
        if st.button("Change My Password"):
            users = load_users()
            me = None
            for r in users:
                if str(r['username']) == user:
                    me = r
                    break
            if not me or str(me['password']) != old_pw:
                st.error("Old password is wrong!")
            elif new_pw1 != new_pw2:
                st.error("New passwords do not match!")
            elif len(new_pw1) < 4:
                st.error("Password must be at least 4")
            else:
                ws = sh.worksheet("Users")
                vals = ws.get_all_values()
                for idx, row in enumerate(vals, start=1):
                    if row and row[0] == user:
                        ws.update_cell(idx, 3, new_pw1)
                        break
                st.success("Password changed! Use the new password next time.")
                st.rerun()

    st.subheader(f"Products: {len(products)} / 200")
    for n, p in products.items():
        if p['stock'] <= 5:
            st.warning(f"LOW STOCK: {n} - Only {p['stock']} left")

    st.subheader("1. Add New Product")
    with st.form("add_prod"):
        name = st.text_input("Product Name")
        price = st.number_input("Price", min_value=0, step=1)
        stock = st.number_input("Stock", min_value=0, step=1)
        if st.form_submit_button("Add Product"):
            if not name:
                st.error("Enter Name")
            elif price <= 0:
                st.error("Enter Price")
            elif len(products) >= 200:
                st.error("Reached 200!")
            else:
                found = None
                for k in products.keys():
                    if k.strip().lower() == name.strip().lower():
                        found = k
                        break
                if found:
                    st.error(f"{found} already exists. Use Edit below.")
                else:
                    sh.worksheet("Products").append_row([name.strip(), price, stock])
                    st.success(f"{name} added!")
                    st.rerun()

    st.subheader("2. Edit Existing Product")
    if products:
        edit_name = st.selectbox("Choose Product to Edit", list(products.keys()), key="edit_sel")
        p = products[edit_name]
        with st.form("edit_prod"):
            new_name = st.text_input("New Name", value=edit_name)
            new_price = st.number_input("New Price", min_value=0, value=p['price'], step=1)
            new_stock = st.number_input("New Stock - Write full number", min_value=0, value=p['stock'], step=1)
            col1, col2 = st.columns(2)
            save = col1.form_submit_button("Save Changes")
            delete = col2.form_submit_button("Delete This Product")
            if save:
                ws = sh.worksheet("Products")
                vals = ws.get_all_values()
                for idx, row in enumerate(vals, start=1):
                    if row and row[0] == edit_name:
                        ws.update_cell(idx, 1, new_name.strip())
                        ws.update_cell(idx, 2, new_price)
                        ws.update_cell(idx, 3, new_stock)
                        break
                st.success("Changes saved!")
                st.rerun()
            if delete:
                ws = sh.worksheet("Products")
                vals = ws.get_all_values()
                for idx, row in enumerate(vals, start=1):
                    if row and row[0] == edit_name:
                        ws.delete_rows(idx)
                        break
                st.success(f"{edit_name} deleted")
                st.rerun()
    else:
        st.info("No products yet. Add the first one above.")

    st.subheader("3. Workers - Add and Change Password")
    with st.form("add_user"):
        uname = st.text_input("New Username")
        upass = st.text_input("Password", type="password")
        urole = st.selectbox("Role", ['Cashier', 'Customer'])
        if st.form_submit_button("Create Account"):
            if not uname or not upass:
                st.error("Enter Username and Password")
            else:
                users = load_users()
                exists = any(str(r['username']).lower() == uname.lower() for r in users)
                if exists:
                    st.error("Username already exists!")
                else:
                    sh.worksheet("Users").append_row([uname, urole, upass])
                    st.success(f"{uname} created - Password: {upass}")
                    st.rerun()
    st.write("Existing users - Owner can change their password:")
    for r in load_users():
        c1, c2, c3 = st.columns([2, 1, 2])
        c1.write(f"{r['username']} - {r['role']}")
        new_pw = c2.text_input(f"New pw {r['username']}", type="password", key=f"npw_{r['username']}", label_visibility="collapsed", placeholder="New password")
        if c3.button("Change", key=f"chpw_{r['username']}"):
            if new_pw:
                ws = sh.worksheet("Users")
                vals = ws.get_all_values()
                for idx, row in enumerate(vals, start=1):
                    if row and row[0] == str(r['username']):
                        ws.update_cell(idx, 3, new_pw)
                        break
                st.success(f"Password for {r['username']} changed to: {new_pw}")
                st.rerun()

    st.subheader("4. Sales")
    total = 0
    for x in sales:
        try:
            total += int(x['total'])
        except:
            pass
    st.write(f"TOTAL: KSh {total}")
    for x in sales:
        st.write(f"{x.get('qty')} x {x.get('product')} = KSh {x.get('total')} | {x.get('cashier')}")
    st.subheader("5. Debts")
    for d in debts:
        try:
            rem = int(d.get('remaining', 0))
        except:
            rem = 0
        if rem > 0:
            st.write(f"🔴 {d.get('customer')} - {d.get('product')} Remaining {rem}")

# ---------- CASHIER ----------
elif st.session_state.page == 'cashier':
    user = st.session_state.user
    st.title(f"🧑‍💼 Cashier - {user}")
    if st.button("Logout"):
        logout()
    with st.expander("🔐 Change My Password"):
        old_pw = st.text_input("Old Password", type="password", key="c_old")
        new_pw1 = st.text_input("New Password", type="password", key="c_new1")
        new_pw2 = st.text_input("Repeat New Password", type="password", key="c_new2")
        if st.button("Change"):
            users = load_users()
            me = None
            for r in users:
                if str(r['username']) == user:
                    me = r
                    break
            if not me or str(me['password']) != old_pw:
                st.error("Old password wrong")
            elif new_pw1 != new_pw2:
                st.error("Do not match")
            else:
                ws = get_db().worksheet("Users")
                vals = ws.get_all_values()
                for idx, row in enumerate(vals, start=1):
                    if row and row[0] == user:
                        ws.update_cell(idx, 3, new_pw1)
                        break
                st.success("Password changed!")
                st.rerun()
    products = load_products()
    sh = get_db()
    st.subheader("🛒 Choose Product")
    search = st.text_input("Search product...")
    filtered = [n for n in products.keys() if search.lower() in n.lower()] if search else list(products.keys())
    for n in filtered[:20]:
        p = products[n]
        c1, c2 = st.columns([3, 1])
        c1.write(f"**{n}** - KSh {p['price']} | Stock {p['stock']}")
        if c2.button("Sell This", key=f"sell_{n}"):
            st.session_state.selected = n
            st.rerun()
    if 'selected' in st.session_state and st.session_state.selected in products:
        n = st.session_state.selected
        p = products[n]
        st.success(f"You selected: {n} - KSh {p['price']}")
        qty = st.number_input("Quantity", min_value=1, value=1)
        pay = st.radio("Payment", ['Cash', 'Deni'])
        deni_name = st.text_input("Deni Name")
        if st.button("SELL", type="primary"):
            if p['stock'] < qty:
                st.error("Not enough stock!")
            elif pay == 'Deni' and not deni_name:
                st.error("Enter deni name")
            else:
                ws = sh.worksheet("Products")
                vals = ws.get_all_values()
                for idx, row in enumerate(vals, start=1):
                    if row and row[0] == n:
                        ws.update_cell(idx, 3, p['stock'] - qty)
                        break
                total = p['price'] * qty
                now = datetime.now().strftime("%H:%M:%S")
                if pay == 'Deni':
                    sh.worksheet("Debts").append_row([deni_name, n, qty, total, 0, total, "FALSE", user, now])
                    st.success(f"DENI: KSh {total}")
                else:
                    sh.worksheet("Sales").append_row([n, qty, total, user, now])
                    st.success(f"RECEIPT: KSh {total}")
                st.rerun()

# ---------- CUSTOMER ----------
elif st.session_state.page == 'customer':
    user = st.session_state.user
    st.title(f"Welcome {user}")
    if st.button("Logout"):
        logout()
    products = load_products()
    debts = load_debts()
    st.subheader("Our Products")
    search = st.text_input("Search...")
    for n, p in products.items():
        if search.lower() in n.lower():
            st.write(f"**{n}** - KSh {p['price']} | Stock {p['stock']}")
    st.subheader("Your Deni")
    my = [d for d in debts if str(d.get('customer', '')).lower() == user.lower() and int(d.get('remaining', 0) or 0) > 0]
    if my:
        for d in my:
            st.write(f"{d.get('product')} - Remaining {d.get('remaining')}")
    else:
        st.success("You have no deni")
