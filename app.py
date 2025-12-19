import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
import plotly.express as px

# إعداد الصفحة وتغيير الاتجاه للعربية
st.set_page_config(page_title="نظام إدارة مبيعات البجامات", layout="wide")

# دالة للربط بقاعدة البيانات
def init_db():
    conn = sqlite3.connect('pajama_store.db')
    c = conn.cursor()
    # جدول المنتجات
    c.execute('''CREATE TABLE IF NOT EXISTS products 
                 (sku TEXT PRIMARY KEY, name TEXT, category TEXT, size TEXT, color TEXT, 
                  cost_price REAL, selling_price REAL, stock INTEGER)''')
    # جدول الطلبات
    c.execute('''CREATE TABLE IF NOT EXISTS orders 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, customer_name TEXT, phone TEXT, 
                  city TEXT, shipping_company TEXT, status TEXT, items_count INTEGER,
                  total_price REAL, shipping_cost REAL, date TEXT, sku TEXT)''')
    conn.commit()
    return conn

conn = init_db()

# --- القائمة الجانبية (Navigation) ---
st.sidebar.title("👕 مستودع البجامات")
menu = ["لوحة التحكم", "إدارة المخزون", "إضافة طلب جديد", "تتبع الشحنات والمرتجع", "التقارير"]
choice = st.sidebar.radio("القائمة الرئيسية", menu)

# --- 1. لوحة التحكم (Dashboard) ---
if choice == "لوحة التحكم":
    st.header("📊 ملخص الأداء العام")
    
    df_prods = pd.read_sql("SELECT * FROM products", conn)
    df_orders = pd.read_sql("SELECT * FROM orders", conn)
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("إجمالي المبيعات", f"{df_orders['total_price'].sum()} ج.م")
    with col2:
        st.metric("عدد الطلبات", len(df_orders))
    with col3:
        delivered = len(df_orders[df_orders['status'] == 'اتسلم'])
        st.metric("طلبات تم تسليمها", delivered)
    with col4:
        low_stock = len(df_prods[df_prods['stock'] < 5])
        st.metric("نواقص المخزون", low_stock)

    if not df_orders.empty:
        st.subheader("تحليل المبيعات")
        fig = px.line(df_orders, x='date', y='total_price', title='حركة المبيعات بمرور الوقت')
        st.plotly_chart(fig, use_container_width=True)

# --- 2. إدارة المخزون ---
elif choice == "إدارة المخزون":
    st.header("📦 إدارة المنتجات والمخزون")
    
    with st.expander("➕ إضافة موديل جديد"):
        with st.form("product_form"):
            col1, col2 = st.columns(2)
            sku = col1.text_input("الكود (SKU)")
            name = col2.text_input("اسم الموديل")
            cat = col1.selectbox("النوع", ["حريمي شتوي", "حريمي صيفي", "رجالي شتوي", "رجالي صيفي", "أطفال"])
            size = col2.selectbox("المقاس", ["S", "M", "L", "XL", "2XL", "3XL"])
            color = col1.text_input("اللون")
            cost = col2.number_input("سعر التكلفة", min_value=0.0)
            price = col1.number_input("سعر البيع", min_value=0.0)
            stock = col2.number_input("الكمية المتاحة", min_value=0)
            
            if st.form_submit_button("حفظ المنتج"):
                conn.execute("INSERT INTO products VALUES (?,?,?,?,?,?,?,?)", 
                             (sku, name, cat, size, color, cost, price, stock))
                conn.commit()
                st.success("تمت إضافة الموديل بنجاح!")

    st.subheader("المخزون الحالي")
    df_prods = pd.read_sql("SELECT * FROM products", conn)
    st.dataframe(df_prods, use_container_width=True)

# --- 3. إضافة طلب جديد ---
elif choice == "إضافة طلب جديد":
    st.header("📝 إنشاء أوردر جديد")
    df_prods = pd.read_sql("SELECT sku, name, selling_price, stock FROM products", conn)
    
    if df_prods.empty:
        st.warning("يجب إضافة منتجات في المخزون أولاً!")
    else:
        with st.form("order_form"):
            c1, c2 = st.columns(2)
            cust_name = c1.text_input("اسم العميل")
            phone = c2.text_input("رقم الموبايل")
            city = c1.selectbox("المحافظة", ["القاهرة", "الجيزة", "الإسكندرية", "الدقهلية", "أخرى"])
            ship_comp = c2.text_input("شركة الشحن")
            
            selected_sku = st.selectbox("اختر البجامة", df_prods['sku'] + " - " + df_prods['name'])
            sku_only = selected_sku.split(" - ")[0]
            qty = st.number_input("عدد القطع", min_value=1, value=1)
            
            price_per_item = df_prods[df_prods['sku'] == sku_only]['selling_price'].values[0]
            total_price = price_per_item * qty
            ship_cost = st.number_input("تكلفة الشحن", value=50.0)
            
            if st.form_submit_button("تأكيد الأوردر"):
                current_stock = df_prods[df_prods['sku'] == sku_only]['stock'].values[0]
                if current_stock >= qty:
                    conn.execute("""INSERT INTO orders (customer_name, phone, city, shipping_company, status, items_count, total_price, shipping_cost, date, sku) 
                                 VALUES (?,?,?,?,?,?,?,?,?,?)""", 
                                 (cust_name, phone, city, ship_comp, 'اتشحن', qty, total_price, ship_cost, datetime.now().strftime("%Y-%m-%d"), sku_only))
                    
                    # خصم من المخزون
                    conn.execute("UPDATE products SET stock = stock - ? WHERE sku = ?", (qty, sku_only))
                    conn.commit()
                    st.success(f"تم تسجيل الأوردر بنجاح! الإجمالي: {total_price}")
                else:
                    st.error("الكمية في المخزون لا تكفي!")

# --- 4. تتبع الشحنات والمرتجع ---
elif choice == "تتبع الشحنات والمرتجع":
    st.header("🚚 تحديث حالات الشحن")
    df_orders = pd.read_sql("SELECT * FROM orders", conn)
    
    for index, row in df_orders.iterrows():
        with st.expander(f"أوردر رقم {row['id']} - العميل: {row['customer_name']} ({row['status']})"):
            new_status = st.selectbox("تغيير الحالة", ["اتشحن", "اتسلم", "مرتجع", "ملغي"], key=f"status_{row['id']}")
            if st.button("تحديث", key=f"btn_{row['id']}"):
                conn.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, row['id']))
                # إذا كان مرتجع، نرجع الكمية للمخزون
                if new_status == "مرتجع":
                    conn.execute("UPDATE products SET stock = stock + ? WHERE sku = ?", (row['items_count'], row['sku']))
                conn.commit()
                st.rerun()

# --- 5. التقارير ---
elif choice == "التقارير":
    st.header("📈 تقارير الأرباح والخسائر")
    df_orders = pd.read_sql("SELECT * FROM orders", conn)
    df_prods = pd.read_sql("SELECT * FROM products", conn)
    
    if not df_orders.empty:
        delivered_orders = df_orders[df_orders['status'] == 'اتسلم']
        total_revenue = delivered_orders['total_price'].sum()
        
        # حساب التكلفة (بناءً على الـ SKU)
        total_cost = 0
        for _, row in delivered_orders.iterrows():
            prod_cost = df_prods[df_prods['sku'] == row['sku']]['cost_price'].values[0]
            total_cost += (prod_cost * row['items_count'])
            
        st.write(f"### إجمالي الإيرادات (المستلم فعلياً): {total_revenue} ج.م")
        st.write(f"### إجمالي تكلفة البضاعة المباعة: {total_cost} ج.م")
        st.write(f"### صافي الربح التقريبي: {total_revenue - total_cost} ج.م")
        
        # تصدير للـ Excel
        st.download_button("تحميل تقرير المبيعات Excel", df_orders.to_csv(), "sales_report.csv", "text/csv")
