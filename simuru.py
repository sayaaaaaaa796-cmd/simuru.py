import telebot
import requests
import json
import math
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# ==========================================
# KONFIGURASI SISTEM & KREDENSIAL
# ==========================================
TOKEN_BOT = "8534324727:AAGGapB60cgFANDqGW7XEX4AjvKH11_dDb8"
API_KEY = "UOBiDKc3YbGbterRLslZeKYkcpaCJLktTzQUf4jA"

bot = telebot.TeleBot(TOKEN_BOT)

# ==========================================
# LOCAL STORAGE (STATE NAVIGATION)
# ==========================================
user_session = {}   # Menyimpan state navigasi (Flow Order, Pagination, dll)

def get_session(chat_id):
    if chat_id not in user_session:
        user_session[chat_id] = {}
    return user_session[chat_id]

# ==========================================
# LAYER 1: ENGINE API (39 ENDPOINT LENGKAP)
# ==========================================
class NokosAPI:
    def __init__(self, api_key):
        self.base_url = "https://simuru.com/api"
        self.api_key = api_key

    def _req(self, endpoint, params=None):
        url = f"{self.base_url}{endpoint}"
        p = {"apikey": "UOBiDKc3YbGbterRLslZeKYkcpaCJLktTzQUf4jA"}
        if params: p.update(params)
        
        headers = {'User-Agent': 'Mozilla/5.0'}
        try:
            req = requests.get(url, params=p, headers=headers, timeout=15)
            data = req.json()
            # Ubah logika agar mengenali kunci 'sukses'
            if 'sukses' in data:
                data['success'] = (data['sukses'] == "benar")
            return data
        except Exception as e:
            return {"success": False, "message": f"Koneksi gagal: {str(e)}"}


    # --- [1-2] ACCOUNT ---
    def get_profile(self): return self._req("/profile")
    def get_balance(self): return self._req("/balance")
    
    # --- [3-6] OTP METADATA ---
    def get_services(self): return self._req("/services")
    def get_countries(self): return self._req("/countries")
    def get_svc_countries(self, s): return self._req(f"/services/{s}/countries")
    def get_operators(self, s, c): return self._req(f"/services/{s}/countries/{c}/operators")
    
    # --- [7-13] ORDER OTP ---
    def create_order(self, sid, cid, op="random"): return self._req("/order/create", {"service_id": sid, "country_id": cid, "operator": op})
    def cancel_order(self, oid): return self._req("/order/cancel", {"order_id": oid})
    def finish_order(self, oid): return self._req("/order/finish", {"order_id": oid})
    def get_active_orders(self): return self._req("/orders/active")
    def get_active_detail(self, oid): return self._req("/orders/active/detail", {"order_id": oid})
    def get_orders_hist(self): return self._req("/orders-history")
    def get_hist_detail(self, oid): return self._req("/orders-history/detail", {"order_id": oid})
    
    # --- [14-19] RENTAL ---
    def get_rental_opt(self, sid, cid): return self._req("/rental/options", {"service_id": sid, "country_id": cid})
    def create_rental(self, sid, cid, dur, op="any"): return self._req("/rental/create", {"service_id": sid, "country_id": cid, "duration": dur, "operator": op})
    def get_extend_opt(self, oid): return self._req("/order/extend-options", {"order_id": oid})
    def extend_rental(self, oid, dur): return self._req("/order/extend", {"order_id": oid, "duration": dur})
    def get_react_opt(self, oid): return self._req("/order/reactivate-options", {"order_id": oid})
    def reactivate_order(self, oid, dur=None): return self._req("/order/reactivate", {"order_id": oid, "duration": dur})
    
    # --- [20-22] MULTI ORDER ---
    def get_multi_svc(self): return self._req("/multi-order/services")
    def get_multi_opt(self): return self._req("/multi-order/options")
    def create_multi(self, dur): return self._req("/multi-order/create", {"duration": dur})
    
    # --- [23-26] GMAIL ---
    def get_gmail_stock(self): return self._req("/gmail/stock")
    def buy_gmail(self): return self._req("/gmail/buy")
    def get_gmail_hist(self): return self._req("/gmail/orders")
    def get_gmail_det(self, oid): return self._req("/gmail/order/detail", {"order_id": oid})
    
    # --- [27-31] EMAIL RENT ---
    def get_email_dom(self, site): return self._req("/email-rent/domains", {"site": site})
    def create_email(self, site, dom): return self._req("/email-rent/create", {"site": site, "domain": dom})
    def get_email_stat(self, rid): return self._req("/email-rent/status", {"rental_id": rid})
    def cancel_email(self, rid): return self._req("/email-rent/cancel", {"rental_id": rid})
    def get_email_hist(self): return self._req("/email-rent/list")
    
    # --- [32-34] DEPOSIT ---
    def create_depo(self, amt): return self._req("/deposit/create", {"amount": amt})
    def get_depo_hist(self): return self._req("/deposits/history")
    def get_depo_stat(self, did): return self._req("/deposit/status", {"deposit_id": did})
    
    # --- [35-39] SMM ---
    def get_smm_plat(self): return self._req("/smm/platforms")
    def get_smm_svc(self): return self._req("/smm/services")
    def create_smm(self, sid, tgt, qty): return self._req("/smm/order/create", {"service_id": sid, "target": tgt, "quantity": qty})
    def get_smm_hist(self): return self._req("/smm/orders")
    def get_smm_stat(self, oid): return self._req("/smm/order/status", {"order_id": oid})

api = NokosAPI(API_KEY)

# ==========================================
# LAYER 2: UI & PAGINATION BUILDER
# ==========================================
def main_menu_markup():
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("📱 Beli Nokos (OTP)", callback_data="menu_otp"),
        InlineKeyboardButton("🔁 Multi Order", callback_data="menu_multi"),
        InlineKeyboardButton("🏠 Rental Nomor", callback_data="menu_rent"),
        InlineKeyboardButton("📧 Beli Gmail", callback_data="menu_gmail"),
        InlineKeyboardButton("🌐 Email Rent", callback_data="menu_emrent"),
        InlineKeyboardButton("📈 Layanan SMM", callback_data="menu_smm"),
        InlineKeyboardButton("💰 Deposit", callback_data="menu_depo"),
        InlineKeyboardButton("👤 Profil & Saldo", callback_data="menu_acc"),
        InlineKeyboardButton("🧾 Riwayat Aktif", callback_data="menu_active")
    )
    return markup

def pagination_keyboard(data_list, prefix, current_page, text_key, id_key, back_data, items_per_page=14):
    markup = InlineKeyboardMarkup(row_width=2)
    total_pages = math.ceil(len(data_list) / items_per_page)
    start_idx = current_page * items_per_page
    end_idx = start_idx + items_per_page
    
    buttons = []
    for item in data_list[start_idx:end_idx]:
        btn_text = str(item.get(text_key, "Unknown"))[:20]
        btn_id = str(item.get(id_key, ""))
        buttons.append(InlineKeyboardButton(btn_text, callback_data=f"{prefix}:{btn_id}"))
    
    markup.add(*buttons)
    
    nav_btns = []
    if current_page > 0:
        nav_btns.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"pg_{prefix}:{current_page-1}"))
    if current_page < total_pages - 1:
        nav_btns.append(InlineKeyboardButton("Next ➡️", callback_data=f"pg_{prefix}:{current_page+1}"))
    
    if nav_btns:
        markup.row(*nav_btns)
    markup.row(InlineKeyboardButton("🔙 Kembali", callback_data=back_data))
    return markup

def safe_edit(chat_id, msg_id, text, markup=None):
    try:
        bot.edit_message_text(text, chat_id, msg_id, reply_markup=markup, parse_mode="HTML")
    except telebot.apihelper.ApiTelegramException as e:
        if "message is not modified" not in str(e).lower():
            raise e

# ==========================================
# LAYER 3: COMMAND HANDLERS
# ==========================================
@bot.message_handler(commands=['start', 'menu'])
def send_welcome(message):
    chat_id = message.chat.id
    text = "🤖 <b>Sistem Bot Beli Nokos Aktif</b>\n\nSelamat datang di pusat layanan API Nokos terpadu. Pilih menu di bawah ini untuk memulai transaksi. Pastikan saldo Anda mencukupi."
    bot.send_message(chat_id, text, reply_markup=main_menu_markup(), parse_mode="HTML")

# ==========================================
# LAYER 4: ROUTER & BUSINESS LOGIC
# ==========================================
@bot.callback_query_handler(func=lambda call: True)
def callback_router(call):
    chat_id = call.message.chat.id
    msg_id = call.message.message_id
    data = call.data
    session = get_session(chat_id)

    # ------------------------------------------------
    # MAIN MENU ROUTING
    # ------------------------------------------------
    if data == "main_menu":
        safe_edit(chat_id, msg_id, "🤖 <b>Sistem Bot Beli Nokos Aktif</b>\nSilakan pilih layanan:", main_menu_markup())
        return

    elif data == "menu_acc":
        prof = api.get_profile()
        bal = api.get_balance()
        txt = "👤 <b>Profil Pengguna</b>\n\n"
        txt += f"Username API: {prof.get('data', {}).get('username', 'N/A')}\n"
        txt += f"Total Saldo: Rp {bal.get('data', {}).get('balance', 0):,}\n"
        mk = InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Menu Utama", callback_data="main_menu"))
        safe_edit(chat_id, msg_id, txt, mk)
    
    # ------------------------------------------------
    # FLOW NOKOS/OTP (NEGARA -> LAYANAN -> OPERATOR -> BELI)
    # ------------------------------------------------
    elif data == "menu_otp":
        bot.answer_callback_query(call.id, "Memuat daftar negara...")
        res = api.get_countries()
        if not res.get("success"): return safe_edit(chat_id, msg_id, f"Error: {res.get('message')}")
        session['otp_countries'] = res.get("data", [])
        mk = pagination_keyboard(session['otp_countries'], "sel_c", 0, "name", "id", "main_menu")
        safe_edit(chat_id, msg_id, "🌍 <b>Pilih Negara:</b>", mk)

    elif data.startswith("pg_sel_c:"):
        page = int(data.split(":")[1])
        mk = pagination_keyboard(session.get('otp_countries', []), "sel_c", page, "name", "id", "main_menu")
        safe_edit(chat_id, msg_id, "🌍 <b>Pilih Negara:</b>", mk)

    elif data.startswith("sel_c:"):
        cid = data.split(":")[1]
        session['current_cid'] = cid
        bot.answer_callback_query(call.id, "Memuat layanan Nokos...")
        res = api.get_services()
        if not res.get("success"): return safe_edit(chat_id, msg_id, f"Error: {res.get('message')}")
        session['otp_services'] = res.get("data", [])
        mk = pagination_keyboard(session['otp_services'], "sel_s", 0, "name", "id", "menu_otp")
        safe_edit(chat_id, msg_id, f"📱 <b>Pilih Layanan Nokos (Negara ID: {cid}):</b>", mk)

    elif data.startswith("pg_sel_s:"):
        page = int(data.split(":")[1])
        mk = pagination_keyboard(session.get('otp_services', []), "sel_s", page, "name", "id", "menu_otp")
        safe_edit(chat_id, msg_id, "📱 <b>Pilih Layanan Nokos:</b>", mk)

    elif data.startswith("sel_s:"):
        sid = data.split(":")[1]
        session['current_sid'] = sid
        cid = session.get('current_cid')
        bot.answer_callback_query(call.id, "Memuat operator...")
        res = api.get_operators(sid, cid)
        ops_data = res.get("data", [])
        if not ops_data:
            ops_data = [{"name": "Random (Auto)", "id": "random"}]
        session['otp_ops'] = ops_data
        mk = pagination_keyboard(ops_data, "sel_o", 0, "name", "id", f"sel_c:{cid}")
        safe_edit(chat_id, msg_id, "📶 <b>Pilih Operator:</b>", mk)

    elif data.startswith("pg_sel_o:"):
        page = int(data.split(":")[1])
        cid = session.get('current_cid')
        mk = pagination_keyboard(session.get('otp_ops', []), "sel_o", page, "name", "id", f"sel_c:{cid}")
        safe_edit(chat_id, msg_id, "📶 <b>Pilih Operator:</b>", mk)

    elif data.startswith("sel_o:"):
        op = data.split(":")[1]
        session['current_op'] = op
        sid = session.get('current_sid')
        cid = session.get('current_cid')
        
        txt = f"🛒 <b>Konfirmasi Pembelian Nokos</b>\n\n"
        txt += f"Negara ID: {cid}\nLayanan ID: {sid}\nOperator: {op}\n"
        txt += "\n<i>Tekan Beli untuk memproses. Pastikan saldo API Anda mencukupi.</i>"
        
        mk = InlineKeyboardMarkup()
        mk.add(InlineKeyboardButton("✅ BELI SEKARANG", callback_data="exec_otp_buy"))
        mk.add(InlineKeyboardButton("🔙 Batal", callback_data=f"sel_s:{sid}"))
        safe_edit(chat_id, msg_id, txt, mk)

    elif data == "exec_otp_buy":
        bot.answer_callback_query(call.id, "Memproses order...")
        res = api.create_order(session['current_sid'], session['current_cid'], session['current_op'])
        if res.get("success"):
            order_id = res['data']['order_id']
            number = res['data']['number']
            
            txt = f"✅ <b>Order Nokos Berhasil!</b>\n\n"
            txt += f"ID Order: {order_id}\n"
            txt += f"Nomor: <code>{number}</code>\n\n"
            txt += "<i>Menunggu SMS/Kode masuk...</i>"
            
            mk = InlineKeyboardMarkup(row_width=2)
            mk.add(
                InlineKeyboardButton("📩 Cek SMS Masuk", callback_data=f"cek_sms:{order_id}"),
                InlineKeyboardButton("❌ Cancel Order", callback_data=f"can_ord:{order_id}"),
                InlineKeyboardButton("✅ Selesai", callback_data=f"fin_ord:{order_id}")
            )
            safe_edit(chat_id, msg_id, txt, mk)
        else:
            safe_edit(chat_id, msg_id, f"❌ <b>Gagal:</b> {res.get('message')}\n\n<i>Cek saldo API Anda.</i>", InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Kembali", callback_data="menu_otp")))

    # ------------------------------------------------
    # NOKOS ACTIONS (CEK, CANCEL, FINISH)
    # ------------------------------------------------
    elif data.startswith("cek_sms:"):
        oid = data.split(":")[1]
        res = api.get_active_detail(oid)
        if res.get("success"):
            status = res['data']['status']
            sms = res['data'].get('sms', 'Belum ada pesan masuk')
            txt = f"🔍 <b>Status Order: {oid}</b>\n\nStatus: {status}\nKode/SMS: <code>{sms}</code>"
            mk = InlineKeyboardMarkup(row_width=2)
            mk.add(InlineKeyboardButton("🔄 Refresh Inbox", callback_data=f"cek_sms:{oid}"))
            mk.add(InlineKeyboardButton("🔙 Menu Utama", callback_data="main_menu"))
            safe_edit(chat_id, msg_id, txt, mk)
        else:
            bot.answer_callback_query(call.id, "Order tidak ditemukan atau sudah ditutup", show_alert=True)

    elif data.startswith("can_ord:"):
        oid = data.split(":")[1]
        res = api.cancel_order(oid)
        safe_edit(chat_id, msg_id, f"Info Cancel: {res.get('message')}", InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Menu Utama", callback_data="main_menu")))

    elif data.startswith("fin_ord:"):
        oid = data.split(":")[1]
        res = api.finish_order(oid)
        safe_edit(chat_id, msg_id, f"Info Finish: {res.get('message')}", InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Menu Utama", callback_data="main_menu")))

    # ------------------------------------------------
    # FITUR SMM
    # ------------------------------------------------
    elif data == "menu_smm":
        res = api.get_smm_plat()
        if not res.get("success"): return bot.answer_callback_query(call.id, "Gagal memuat platform")
        session['smm_plats'] = res.get("data", [])
        mk = pagination_keyboard(session['smm_plats'], "smm_p", 0, "name", "id", "main_menu")
        safe_edit(chat_id, msg_id, "📈 <b>Pilih Platform SMM:</b>", mk)

    elif data.startswith("pg_smm_p:"):
        page = int(data.split(":")[1])
        mk = pagination_keyboard(session.get('smm_plats', []), "smm_p", page, "name", "id", "main_menu")
        safe_edit(chat_id, msg_id, "📈 <b>Pilih Platform SMM:</b>", mk)

    elif data.startswith("smm_p:"):
        pid = data.split(":")[1]
        res = api.get_smm_svc()
        filtered_svc = [s for s in res.get("data", []) if str(s.get("platform_id")) == str(pid)]
        if not filtered_svc: filtered_svc = res.get("data", [])
        session['smm_svcs'] = filtered_svc
        mk = pagination_keyboard(filtered_svc, "smm_s", 0, "name", "id", "menu_smm")
        safe_edit(chat_id, msg_id, "🛒 <b>Pilih Layanan SMM:</b>", mk)

    elif data.startswith("pg_smm_s:"):
        page = int(data.split(":")[1])
        mk = pagination_keyboard(session.get('smm_svcs', []), "smm_s", page, "name", "id", "menu_smm")
        safe_edit(chat_id, msg_id, "🛒 <b>Pilih Layanan SMM:</b>", mk)

    elif data.startswith("smm_s:"):
        sid = data.split(":")[1]
        session['smm_current_sid'] = sid
        msg = bot.send_message(chat_id, "🔗 <b>Masukkan Link/Target SMM:</b>\n<i>Ketik dan kirim link target...</i>", parse_mode="HTML")
        bot.register_next_step_handler(msg, process_smm_target)

    # ------------------------------------------------
    # FITUR GMAIL
    # ------------------------------------------------
    elif data == "menu_gmail":
        res = api.get_gmail_stock()
        stk = res.get("data", {}).get("stock", 0) if res.get("success") else "Error/Kosong"
        txt = f"📧 <b>Pembelian Akun Gmail</b>\n\nStok Tersedia: {stk}\n\nTekan tombol di bawah untuk membeli."
        mk = InlineKeyboardMarkup()
        mk.add(InlineKeyboardButton("🛒 Beli 1 Akun Gmail", callback_data="exec_gmail"))
        mk.add(InlineKeyboardButton("🔙 Menu Utama", callback_data="main_menu"))
        safe_edit(chat_id, msg_id, txt, mk)

    elif data == "exec_gmail":
        bot.answer_callback_query(call.id, "Memproses pembelian...")
        res = api.buy_gmail()
        txt = f"Hasil Pembelian:\n<code>{json.dumps(res, indent=2)}</code>"
        safe_edit(chat_id, msg_id, txt, InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Kembali", callback_data="menu_gmail")))

    # ------------------------------------------------
    # FITUR DEPOSIT
    # ------------------------------------------------
    elif data == "menu_depo":
        msg = bot.send_message(chat_id, "💰 <b>Masukkan Jumlah Deposit:</b>\n<i>Ketik angka nominal (Contoh: 50000)</i>", parse_mode="HTML")
        bot.register_next_step_handler(msg, process_deposit)

    # ------------------------------------------------
    # RIWAYAT AKTIF
    # ------------------------------------------------
    elif data == "menu_active":
        res = api.get_active_orders()
        data_list = res.get("data", [])
        if not data_list:
            safe_edit(chat_id, msg_id, "Tidak ada order Nokos aktif saat ini.", InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Kembali", callback_data="main_menu")))
            return
        txt = "🧾 <b>Order Nokos Aktif</b>\n\n"
        for o in data_list[:5]:
            txt += f"ID: {o.get('id')} | No: {o.get('number')}\n"
        mk = InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Menu Utama", callback_data="main_menu"))
        safe_edit(chat_id, msg_id, txt, mk)

    # ------------------------------------------------
    # MULTI ORDER & RENTAL (Fallback)
    # ------------------------------------------------
    elif data in ["menu_multi", "menu_rent", "menu_emrent"]:
        bot.answer_callback_query(call.id, "Memproses data Endpoint...")
        res = api.get_multi_svc() if data == "menu_multi" else (api.get_rental_opt(1,1) if data == "menu_rent" else api.get_email_hist())
        safe_edit(chat_id, msg_id, f"📡 <b>Respon Data:</b>\n\n<code>{str(res)[:500]}...</code>", InlineKeyboardMarkup().add(InlineKeyboardButton("🔙 Kembali", callback_data="main_menu")))


# ==========================================
# LAYER 5: INPUT HANDLERS (NEXT STEP)
# ==========================================
def process_smm_target(message):
    chat_id = message.chat.id
    target = message.text
    session = get_session(chat_id)
    session['smm_target'] = target
    
    msg = bot.send_message(chat_id, "🔢 <b>Masukkan Jumlah (Quantity):</b>\n<i>Contoh: 1000</i>", parse_mode="HTML")
    bot.register_next_step_handler(msg, process_smm_qty)

def process_smm_qty(message):
    chat_id = message.chat.id
    try:
        qty = int(message.text)
    except ValueError:
        bot.send_message(chat_id, "❌ Jumlah harus berupa angka. Silakan ulangi dari menu SMM.")
        return
        
    session = get_session(chat_id)
    sid = session.get('smm_current_sid')
    target = session.get('smm_target')
    
    bot.send_message(chat_id, "⏳ Memproses order SMM...")
    res = api.create_smm(sid, target, qty)
    
    txt = f"📊 <b>Hasil Order SMM</b>\n\nStatus: {res.get('success')}\nPesan: {res.get('message')}"
    if res.get('success'):
        txt += f"\nData: <code>{json.dumps(res.get('data'), indent=2)}</code>"
        
    bot.send_message(chat_id, txt, parse_mode="HTML", reply_markup=main_menu_markup())

def process_deposit(message):
    chat_id = message.chat.id
    try:
        amt = int(message.text)
    except ValueError:
        bot.send_message(chat_id, "❌ Nominal harus berupa angka.")
        return
        
    res = api.create_depo(amt)
    txt = f"💳 <b>Invoice Deposit API</b>\n\nStatus: {res.get('success')}\nPesan: {res.get('message')}"
    if res.get('success'):
        txt += f"\n\nSilakan transfer sesuai instruksi dari sistem API."
        
    bot.send_message(chat_id, txt, parse_mode="HTML", reply_markup=main_menu_markup())


# ==========================================
# EXECUTION ENGINE
# ==========================================
if __name__ == "__main__":
    print("========================================")
    print(" ENGINE BOT BELI NOKOS STARTED          ")
    print(" 39 API Endpoints Loaded Successfully   ")
    print(" No Free Balance / Limit Mode Active    ")
    print("========================================")
    
    while True:
        try:
            bot.polling(none_stop=True, interval=0, timeout=20)
        except Exception as err:
            print(f"Connection Error: {err}. Restarting in 3 seconds...")
            import time
            time.sleep(3)
