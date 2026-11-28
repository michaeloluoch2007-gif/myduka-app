import streamlit as st
import gspread
import hashlib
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
    # KILA DUKA BADILISHA JINA HAPA - Mfano "MyDuka - Duka A"
    sheet = client.open("MyDuka DB")
    return sheet

def load_users():
    sh = get_db()
    ws = sh.worksheet("Users")
    return ws.get_all_records()

def load_products():
    sh = get_db()
    ws = sh.worksheet("Products")
    rows = ws.get_all_records()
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

# ---------- 0. SETUP - MARA YA KWANZA TU, APP IKO EMPTY ----------
if st.session_state.page == 'setup_check':
    users = load_users()
    if len(users) == 0:
        st.session_state.page = 'setup'
        st.rerun()
    else:
        st.session_state.page = 'login'
        st.rerun()

if st.session_state.page == 'setup':
    st.title("🛒 Karibu MyDuka!")
    st.write("Hii ni mara ya kwanza kufungua app. Tengeneza akaunti ya Owner wa duka hili.")
    st.info("Baada ya hapa, app itakuwa ya duka lako peke yako. Hakuna mtu mwingine anayeweza kuingia bila password yako.")
    duka = st.text_input("Jina la Duka lako - mfano Duka la Mama Njoroge")
    u = st.text_input("Tengeneza Username ya Owner - mfano boss")
    pw1 = st.text_input("Tengeneza Password", type="password")
    pw2 = st.text_input("Rudia Password", type="password")
    if st.button("Tengeneza Duka Langu", type="primary"):
        if not duka or not u or not pw1:
            st.error("Jaza sehemu zote")
        elif pw1 != pw2:
            st.error("Password hazifanani!")
        elif len(pw1) < 4:
            st.error("Password iwe angalau herufi 4")
        else:
            sh = get_db()
            ws = sh.worksheet("Users")
            ws.append_row([u.strip(), "Owner", pw1])
            # Hifadhi jina la duka kwenye row ya kwanza ya Settings kama ipo
            try:
                ws2 = sh.worksheet("Settings")
                ws2.append_row(["duka_name", duka])
            except:
                pass
            st.success(f"✅ Hongera! Duka '{duka}' limetengenezwa. Sasa ingia na Username: {u}")
            st.session_state.page = 'login'
            st.rerun()

# ---------- LOGIN ----------
elif st.session_state.page == 'login':
    st.title("🛒 MyDuka - Login")
    u = st.text_input("Username")
    pw = st.text_input("Password", type="password")
    if st.button("Login", type="primary"):
        if not u or not pw:
            st.error("Weka Username na Password")
        else:
            users = load_users()
            found = None
            for row in users:
                if str(row['username']).strip().lower() == u.strip().lower():
                    found = row
                    break
            if not found:
                st.error("Username haipo")
            elif str(found['password']) == pw:
                st.session_state.user = str(found['username'])
                st.session_state.role = str(found['role'])
                st.session_state.page = str(found['role']).lower()
                st.rerun()
            else:
                st.error("Password sio sahihi!")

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

    # --- BADILISHA PASSWORD YAKO ---
    st.subheader("🔐 Badilisha Password Yako")
    with st.expander("Bonyeza hapa kubadilisha password"):
        old_pw = st.text_input("Password ya Zamani", type="password", key="old_pw")
        new_pw1 = st.text_input("Password Mpya", type="password", key="new_pw1")
        new_pw2 = st.text_input("Rudia Password Mpya", type="password", key="new_pw2")
        if st.button("Badilisha Password Yangu"):
            users = load_users()
            me = None
            for r in users:
                if str(r['username']) == user:
                    me = r
                    break
            if not me or str(me['password']) != old_pw:
                st.error("Password ya zamani sio sahihi!")
            elif new_pw1 != new_pw2:
                st.error("Password mpya hazifanani!")
            elif len(new_pw1) < 4:
                st.error("Password iwe angalau 4")
            else:
                ws = sh.worksheet("Users")
                vals = ws.get_all_values()
                for idx, row in enumerate(vals, start=1):
                    if row and row[0] == user:
                        ws.update_cell(idx, 3, new_pw1)
                        break
                st.success("✅ Password imebadilika! Tumia password mpya next time.")
                st.rerun()

    st.subheader(f"Bidhaa: {len(products)} / 200")
    for n, p in products.items():
        if p['stock'] <= 5:
            st.warning(f"LOW STOCK: {n} - Imebaki {p['stock']}")

    # --- ONGEZA BIDHAA ---
    st.subheader("1. Ongeza Bidhaa Mpya")
    with st.form("add_prod"):
        name = st.text_input("Jina la Bidhaa")
        price = st.number_input("Bei", min_value=0, step=1)
        stock = st.number_input("Stock", min_value=0, step=1)
        if st.form_submit_button("Ongeza Bidhaa"):
            if not name:
                st.error("Weka Jina")
            elif price <= 0:
                st.error("Weka Bei")
            elif len(products) >= 200:
                st.error("Imefika 200!")
            else:
                found = None
                for k in products.keys():
                    if k.strip().lower() == name.strip().lower():
                        found = k
                        break
                if found:
                    st.error(f"❌ {found} ipo tayari na Stock {products[found]['stock']}. Sijaongeza chochote. Tumia Restock au Edit.")
                else:
                    sh.worksheet("Products").append_row([name.strip(), price, stock])
                    st.success(f"✅ {name} imeongezwa!")
                    st.rerun()

    # --- EDIT BIDHAA - MPYA ---
    st.subheader("2. Edit Bidhaa Iliyopo")
    if products:
        edit_name = st.selectbox("Chagua Bidhaa ya Ku-edit", list(products.keys()), key="edit_sel")
        p = products[edit_name]
        with st.form("edit_prod"):
            new_name = st.text_input("Jina Jipya", value=edit_name)
            new_price = st.number_input("Bei Mpya", min_value=0, value=p['price'], step=1)
            new_stock = st.number_input("Stock Mpya - Andika namba kamili", min_value=0, value=p['stock'], step=1)
            st.write(f"Stock ya sasa: {p['stock']} - Ukibadilisha hapa, itakuwa {new_stock} (haiongezi, inabadilisha)")
            col1, col2 = st.columns(2)
            save = col1.form_submit_button("Hifadhi Mabadiliko")
            delete = col2.form_submit_button("Futa Bidhaa Hii", type="secondary")
            if save:
                # Kama jina limebadilika na jina jipya lipo, zuia
                if new_name.strip().lower() != edit_name.strip().lower():
                    dup = any(k.strip().lower() == new_name.strip().lower() for k in products.keys())
                    if dup:
                        st.error("Jina hilo jipya lipo tayari!")
                    else:
                        ws = sh.worksheet("Products")
                        vals = ws.get_all_values()
                        for idx, row in enumerate(vals, start=1):
                            if row and row[0] == edit_name:
                                ws.update_cell(idx, 1, new_name.strip())
                                ws.update_cell(idx, 2, new_price)
                                ws.update_cell(idx, 3, new_stock)
                                break
                        st.success(f"✅ {edit_name} -> {new_name} imebadilishwa!")
                        st.rerun()
                else:
                    ws = sh.worksheet("Products")
                    vals = ws.get_all_values()
                    for idx, row in enumerate(vals, start=1):
                        if row and row[0] == edit_name:
                            ws.update_cell(idx, 2, new_price)
                            ws.update_cell(idx, 3, new_stock)
                            break
                    st.success("✅ Bei na Stock zimebadilishwa!")
                    st.rerun()
            if delete:
                ws = sh.worksheet("Products")
                vals = ws.get_all_values()
                for idx, row in enumerate(vals, start=1):
                    if row and row[0] == edit_name:
                        ws.delete_rows(idx)
                        break
                st.success(f"{edit_name} imefutwa")
                st.rerun()
    else:
        st.info("Hakuna bidhaa bado. Ongeza ya kwanza hapo juu.")

    # --- ONGEZA / BADILISHA MTUMIAJI NA PASSWORD ---
    st.subheader("3. Wafanyakazi - Ongeza na Badilisha Password")
    with st.form("add_user"):
        uname = st.text_input("Username mpya")
        upass = st.text_input("Password", type="password")
        urole = st.selectbox("Role", ['Cashier', 'Customer'])
        if st.form_submit_button("Tengeneza Account"):
            if not uname or not upass:
                st.error("Weka Username na Password")
            else:
                users = load_users()
                exists = any(str(r['username']).lower() == uname.lower() for r in users)
                if exists:
                    st.error("Username ipo tayari!")
                else:
                    sh.worksheet("Users").append_row([uname, urole, upass])
                    st.success(f"✅ {uname} ametengenezwa - Password: {upass}")
                    st.rerun()
    st.write("Watumiaji waliopo - Owner anaweza kubadilisha password yao:")
    for r in load_users():
        c1, c2, c3 = st.columns([2, 1, 2])
        c1.write(f"{r['username']} - {r['role']}")
        new_pw = c2.text_input(f"Password mpya {r['username']}", type="password", key=f"npw_{r['username']}", label_visibility="collapsed", placeholder="Password mpya")
        if c3.button(f"Badilisha", key=f"chpw_{r['username']}"):
            if new_pw:
                ws = sh.worksheet("Users")
                vals = ws.get_all_values()
                for idx, row in enumerate(vals, start=1):
                    if row and row[0] == str(r['username']):
                        ws.update_cell(idx, 3, new_pw)
                        break
                st.success(f"Password ya {r['username']} imebadilika kuwa: {new_pw}")
                st.rerun()
            else:
                st.error("Weka password mpya")

    # --- MAUZO NA DENI ---
    st.subheader("4. Mauzo")
    total = 0
    for x in sales:
        try:
            total += int(x['total'])
        except:
            pass
    st.write(f"JUMLA: KSh {total}")
    for x in sales:
        st.write(f"{x.get('qty')} x {x.get('product')} = KSh {x.get('total')} | {x.get('cashier')}")
    st.subheader("5. Deni")
    for d in debts:
        try:
            rem = int(d.get('remaining', 0))
        except:
            rem = 0
        if rem > 0:
            st.write(f"🔴 {d.get('customer')} - {d.get('product')} Imebaki {rem}")

# ---------- CASHIER ----------
elif st.session_state.page == 'cashier':
    user = st.session_state.user
    st.title(f"🧑‍💼 Cashier - {user}")
    if st.button("Logout"):
        logout()
    # Cashier pia anaweza kubadilisha password yake
    with st.expander("🔐 Badilisha Password Yangu"):
        old_pw = st.text_input("Password ya Zamani", type="password", key="c_old")
        new_pw1 = st.text_input("Password Mpya", type="password", key="c_new1")
        new_pw2 = st.text_input("Rudia Password Mpya", type="password", key="c_new2")
        if st.button("Badilisha"):
            users = load_users()
            me = None
            for r in users:
                if str(r['username']) == user:
                    me = r
                    break
            if not me or str(me['password']) != old_pw:
                st.error("Password ya zamani sio sahihi")
            elif new_pw1 != new_pw2:
                st.error("Hazifanani")
            else:
                ws = get_db().worksheet("Users")
                vals = ws.get_all_values()
                for idx, row in enumerate(vals, start=1):
                    if row and row[0] == user:
                        ws.update_cell(idx, 3, new_pw1)
                        break
                st.success("Password imebadilika!")
                st.rerun()
    products = load_products()
    sh = get_db()
    st.subheader("🛒 Chagua Bidhaa")
    search = st.text_input("Tafuta bidhaa...")
    filtered = [n for n in products.keys() if search.lower() in n.lower()] if search else list(products.keys())
    for n in filtered[:20]:
        p = products[n]
        c1, c2 = st.columns([3, 1])
        c1.write(f"**{n}** - KSh {p['price']} | Stock {p['stock']}")
        if c2.button("Uza Hii", key=f"sell_{n}"):
            st.session_state.selected = n
            st.rerun()
    if 'selected' in st.session_state and st.session_state.selected in products:
        n = st.session_state.selected
        p = products[n]
        st.success(f"Umechagua: {n} - KSh {p['price']}")
        qty = st.number_input("Idadi", min_value=1, value=1)
        pay = st.radio("Malipo", ['Cash', 'Deni'])
        deni_name = st.text_input("Jina la Mdeni")
        if st.button("UZA", type="primary"):
            if p['stock'] < qty:
                st.error("Stock haitoshi!")
            elif pay == 'Deni' and not deni_name:
                st.error("Weka jina la mdeni")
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
                    st.success(f"RISITI: KSh {total}")
                st.rerun()

# ---------- CUSTOMER ----------
elif st.session_state.page == 'customer':
    user = st.session_state.user
    st.title(f"Karibu {user}")
    if st.button("Logout"):
        logout()
    products = load_products()
    debts = load_debts()
    st.subheader("Bidhaa Zetu")
    search = st.text_input("Tafuta...")
    for n, p in products.items():
        if search.lower() in n.lower():
            st.write(f"**{n}** - KSh {p['price']} | Stock {p['stock']}")
    st.subheader("Deni Lako")
    my = [d for d in debts if str(d.get('customer', '')).lower() == user.lower() and int(d.get('remaining', 0) or 0) > 0]
    if my:
        for d in my:
            st.write(f"{d.get('product')} - Imebaki {d.get('remaining')}")
    else:
        st.success("Hauna deni")
