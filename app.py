import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime, timedelta
from io import BytesIO

# إعداد الصفحة
st.set_page_config(
    page_title="نظام إدارة مبيعات البجامات",
    layout="wide",
    initial_sidebar_state="expanded",
    page_icon="👕"
)

# Custom CSS
st.markdown("""
<style>
    .main {
        direction: rtl;
        text-align: right;
    }
    h1, h2, h3 {
        color: #667eea;
    }
</style>
""", unsafe_allow_html=True)

# Database functions
@st.cache_resource
def init_db():
    conn = sqlite3.connect('pajama_store.db', check_same_thread=False)
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS products 
                 (sku TEXT PRIMARY KEY, 
                  name TEXT NOT NULL, 
                  category TEXT, 
                  size TEXT, 
                  color TEXT, 
                  cost_price REAL NOT NULL, 
                  selling_price REAL NOT NULL, 
                  stock INTEGER DEFAULT 0,
                  created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS orders 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  order_number TEXT UNIQUE,
                  customer_name TEXT NOT NULL, 
                  phone TEXT, 
                  city TEXT, 
                  shipping_company TEXT, 
                  status TEXT DEFAULT 'قيد الانتظار', 
                  items_count INTEGER,
                  total_price REAL, 
                  shipping_cost REAL DEFAULT 0, 
                  date TEXT,
                  sku TEXT,
                  return_reason TEXT,
                  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (sku) REFERENCES products(sku))''')
    
    conn.commit()
    return conn

conn = init_db()

def get_products_df():
    return pd.read_sql("SELECT * FROM products ORDER BY created_at DESC", conn)

def get_orders_df():
    return pd.read_sql("SELECT * FROM orders ORDER BY date DESC, created_at DESC", conn)

def generate_order_number():
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return f"ORD-{timestamp}"

def export_to_excel(df, filename):
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='البيانات')
    return output.getvalue()

# Sidebar
st.sidebar.title("👕 نظام إدارة البجامات")
st.sidebar.markdown("---")

menu = ["📊 لوحة التحكم", "📦 إدارة المخزون", "➕ إضافة طلب جديد", 
        "🚚 تتبع الشحنات", "📈 التقارير"]
choice = st.sidebar.radio("القائمة الرئيسية", menu)

# Dashboard
if choice == "📊 لوحة التحكم":
    st.title("📊 لوحة التحكم")
    
    df_prods = get_products_df()
    df_orders = get_orders_df()
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("📦 إجمالي الطلبات", len(df_orders))
    
    with col2:
        delivered = len(df_orders[df_orders['status'] == 'تم التسليم'])
        st.metric("✅ طلبات مسلمة", delivered)
    
    with col3:
        total_sales = df_orders[df_orders['status'] == 'تم التسليم']['total_price'].sum()
        st.metric("💰 إجمالي المبيعات", f"{total_sales:,.0f} ج.م")
    
    with col4:
        low_stock = len(df_prods[df_prods['stock'] < 10])
        st.metric("⚠️ تحذير مخزون", low_stock)
    
    st.markdown("---")
    
    if not df_orders.empty:
        st.subheader("📋 آخر الطلبات")
        recent = df_orders.head(10)[['order_number', 'customer_name', 'city', 'total_price', 'status', 'date']]
        recent.columns = ['رقم الطلب', 'العميل', 'المحافظة', 'الإجمالي', 'الحالة', 'التاريخ']
        st.dataframe(recent, use_container_width=True, hide_index=True)
    
    if not df_prods.empty and len(df_prods[df_prods['stock'] < 10]) > 0:
        st.warning("⚠️ **تحذير:** هناك منتجات على وشك النفاذ!")
        low = df_prods[df_prods['stock'] < 10][['sku', 'name', 'stock']]
        st.dataframe(low, use_container_width=True, hide_index=True)

# Products
elif choice == "📦 إدارة المخزون":
    st.title("📦 إدارة المخزون")
    
    tab1, tab2 = st.tabs(["➕ إضافة منتج", "📋 المخزون"])
    
    with tab1:
        with st.form("product_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            
            with col1:
                sku = st.text_input("الكود (SKU) *")
                name = st.text_input("اسم المنتج *")
                category = st.selectbox("النوع", ["حريمي شتوي", "حريمي صيفي", "رجالي شتوي", "رجالي صيفي", "أطفال"])
                size = st.selectbox("المقاس", ["S", "M", "L", "XL", "XXL", "XXXL"])
            
            with col2:
                color = st.text_input("اللون *")
                cost_price = st.number_input("سعر التكلفة", min_value=0.0, step=10.0)
                selling_price = st.number_input("سعر البيع", min_value=0.0, step=10.0)
                stock = st.number_input("الكمية", min_value=0, step=1)
            
            submitted = st.form_submit_button("💾 حفظ")
            
            if submitted:
                if not sku or not name:
                    st.error("⚠️ املأ الحقول المطلوبة!")
                else:
                    try:
                        conn.execute("""INSERT INTO products 
                                     (sku, name, category, size, color, cost_price, selling_price, stock) 
                                     VALUES (?,?,?,?,?,?,?,?)""", 
                                     (sku, name, category, size, color, cost_price, selling_price, stock))
                        conn.commit()
                        st.success(f"✅ تم إضافة {name}")
                        st.rerun()
                    except:
                        st.error("❌ الكود موجود!")
    
    with tab2:
        df_prods = get_products_df()
        
        if not df_prods.empty:
            st.dataframe(df_prods[['sku', 'name', 'category', 'size', 'color', 'cost_price', 'selling_price', 'stock']], 
                        use_container_width=True, hide_index=True)
            
            st.download_button(
                "📥 تحميل Excel",
                export_to_excel(df_prods, "products.xlsx"),
                f"products_{datetime.now().strftime('%Y%m%d')}.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        else:
            st.info("لا توجد منتجات")

# Orders
elif choice == "➕ إضافة طلب جديد":
    st.title("➕ طلب جديد")
    
    df_prods = get_products_df()
    available = df_prods[df_prods['stock'] > 0]
    
    if available.empty:
        st.warning("⚠️ لا توجد منتجات متاحة!")
    else:
        with st.form("order_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            
            with col1:
                cust_name = st.text_input("اسم العميل *")
                phone = st.text_input("الموبايل *")
                city = st.selectbox("المحافظة", ["القاهرة", "الجيزة", "الإسكندرية", "أخرى"])
            
            with col2:
                ship_comp = st.text_input("شركة الشحن *")
                product_opts = available.apply(lambda x: f"{x['sku']} - {x['name']} - متاح: {x['stock']}", axis=1).tolist()
                selected = st.selectbox("المنتج *", product_opts)
                sku = selected.split(" - ")[0]
            
            max_qty = available[available['sku'] == sku]['stock'].values[0]
            qty = st.number_input("الكمية", min_value=1, max_value=max_qty, value=1)
            
            price = available[available['sku'] == sku]['selling_price'].values[0]
            total = price * qty
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("سعر القطعة", f"{price:.2f} ج.م")
            with col2:
                ship_cost = st.number_input("الشحن", value=50.0)
            with col3:
                st.metric("الإجمالي", f"{total + ship_cost:.2f} ج.م")
            
            order_date = st.date_input("التاريخ", datetime.now())
            status = st.selectbox("الحالة", ["قيد الانتظار", "تم الشحن", "تم التسليم", "مرتجع", "ملغي"])
            
            submitted = st.form_submit_button("✅ تأكيد")
            
            if submitted:
                if not cust_name or not phone:
                    st.error("⚠️ املأ البيانات المطلوبة!")
                else:
                    order_number = generate_order_number()
                    
                    conn.execute("""INSERT INTO orders 
                                 (order_number, customer_name, phone, city, shipping_company, 
                                  status, items_count, total_price, shipping_cost, date, sku) 
                                 VALUES (?,?,?,?,?,?,?,?,?,?,?)""", 
                                 (order_number, cust_name, phone, city, ship_comp, status, 
                                  qty, total, ship_cost, order_date.strftime("%Y-%m-%d"), sku))
                    
                    if status != "ملغي":
                        conn.execute("UPDATE products SET stock = stock - ? WHERE sku = ?", (qty, sku))
                    
                    conn.commit()
                    st.success(f"✅ تم الحفظ! رقم الطلب: {order_number}")
                    st.balloons()

# Tracking
elif choice == "🚚 تتبع الشحنات":
    st.title("🚚 تتبع الشحنات")
    
    df_orders = get_orders_df()
    
    if not df_orders.empty:
        for _, row in df_orders.iterrows():
            with st.expander(f"🔖 {row['order_number']} - {row['customer_name']} - {row['status']}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**📞 الموبايل:** {row['phone']}")
                    st.write(f"**📍 المحافظة:** {row['city']}")
                    st.write(f"**🚚 الشحن:** {row['shipping_company']}")
                
                with col2:
                    st.write(f"**💰 الإجمالي:** {row['total_price']:.2f} ج.م")
                    st.write(f"**📦 القطع:** {row['items_count']}")
                    st.write(f"**📅 التاريخ:** {row['date']}")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    statuses = ["قيد الانتظار", "تم الشحن", "تم التسليم", "مرتجع", "ملغي"]
                    new_status = st.selectbox("الحالة", statuses, 
                                            index=statuses.index(row['status']),
                                            key=f"s_{row['id']}")
                
                with col2:
                    if st.button("💾 تحديث", key=f"b_{row['id']}"):
                        if row['status'] != "مرتجع" and new_status == "مرتجع":
                            conn.execute("UPDATE products SET stock = stock + ? WHERE sku = ?", 
                                       (row['items_count'], row['sku']))
                        elif row['status'] == "مرتجع" and new_status != "مرتجع":
                            conn.execute("UPDATE products SET stock = stock - ? WHERE sku = ?", 
                                       (row['items_count'], row['sku']))
                        
                        conn.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, row['id']))
                        conn.commit()
                        st.success("✅ تم التحديث!")
                        st.rerun()
    else:
        st.info("لا توجد طلبات")

# Reports
elif choice == "📈 التقارير":
    st.title("📈 التقارير والأرباح")
    
    df_orders = get_orders_df()
    df_prods = get_products_df()
    
    if not df_orders.empty:
        col1, col2, col3 = st.columns(3)
        
        with col1:
            report_type = st.selectbox("نوع التقرير", ["يومي", "أسبوعي", "شهري", "مخصص"])
        
        today = datetime.now()
        
        if report_type == "يومي":
            date_from = date_to = today
        elif report_type == "أسبوعي":
            date_from = today - timedelta(days=7)
            date_to = today
        elif report_type == "شهري":
            date_from = today - timedelta(days=30)
            date_to = today
        else:
            with col2:
                date_from = st.date_input("من", today - timedelta(days=30))
            with col3:
                date_to = st.date_input("إلى", today)
        
        filtered = df_orders[
            (pd.to_datetime(df_orders['date']) >= pd.to_datetime(date_from)) &
            (pd.to_datetime(df_orders['date']) <= pd.to_datetime(date_to))
        ]
        
        delivered = filtered[filtered['status'] == 'تم التسليم']
        
        total_revenue = delivered['total_price'].sum()
        total_cost = 0
        
        for _, order in delivered.iterrows():
            prod = df_prods[df_prods['sku'] == order['sku']]
            if not prod.empty:
                total_cost += prod.iloc[0]['cost_price'] * order['items_count']
        
        net_profit = total_revenue - total_cost
        
        st.markdown("### 💰 الملخص المالي")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("الإيرادات", f"{total_revenue:,.0f} ج.م")
        with col2:
            st.metric("التكلفة", f"{total_cost:,.0f} ج.م")
        with col3:
            st.metric("الربح الصافي", f"{net_profit:,.0f} ج.م")
        with col4:
            st.metric("المبيعات", len(delivered))
        
        st.markdown("---")
        
        if not delivered.empty:
            st.subheader("📋 تفاصيل المبيعات")
            
            product_report = []
            for sku in delivered['sku'].unique():
                orders = delivered[delivered['sku'] == sku]
                prod = df_prods[df_prods['sku'] == sku]
                
                if not prod.empty:
                    qty = orders['items_count'].sum()
                    revenue = orders['total_price'].sum()
                    cost = prod.iloc[0]['cost_price'] * qty
                    profit = revenue - cost
                    
                    product_report.append({
                        'الكود': sku,
                        'المنتج': prod.iloc[0]['name'],
                        'الكمية': qty,
                        'المبيعات': f"{revenue:.2f} ج.م",
                        'التكلفة': f"{cost:.2f} ج.م",
                        'الربح': f"{profit:.2f} ج.م"
                    })
            
            report_df = pd.DataFrame(product_report)
            st.dataframe(report_df, use_container_width=True, hide_index=True)
            
            st.download_button(
                "📥 تحميل Excel",
                export_to_excel(report_df, "report.xlsx"),
                f"report_{datetime.now().strftime('%Y%m%d')}.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
    else:
        st.info("لا توجد بيانات للتقارير")

st.sidebar.markdown("---")
st.sidebar.info("💻 نظام إدارة البجامات")
