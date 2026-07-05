import os
import asyncio
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

# ========== CONFIGURATION ==========
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8703698121:AAHixfAPBX_qYHbtKE2ag4kSN2tKHKyQleM")

# Admin List (သင့် User ID နဲ့ သူငယ်ချင်း User ID ထည့်ပါ)
ADMIN_IDS = [8256261854, 7835189033]  # <-- သင့် ID နဲ့ သူငယ်ချင်း ID ထည့်ပါ
ADMIN_USERNAMES = ["@Jack_Hanma_529", "@Sukoromi_870"]

# Loop ပို့တဲ့ကြားကာလ (စက္ကန့်)
LOOP_INTERVAL = 1  # <-- ၁ စက္ကန့်တစ်ခါ ပို့မယ်

# ========== GLOBAL VARIABLES ==========
user_groups = {}  # {user_id: [group_id, group_id, ...]}
active_loops = {}  # {user_id: asyncio.Task}
loop_messages = {}  # {user_id: message_data}
loop_targets = {}  # {user_id: [group_id, ...]}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ========== ADMIN CHECK ==========
def is_admin(user_id):
    return user_id in ADMIN_IDS

# ========== COMMAND HANDLERS ==========

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ သင်သည် Bot ကိုအသုံးပြုခွင့်မရှိပါ။")
        return
    
    # Add to Group Button
    keyboard = [[InlineKeyboardButton("➕ Add me to group", url=f"https://t.me/{context.bot.username}?startgroup=bot")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"✅ မင်္ဂလာပါ Admin {update.effective_user.first_name}!\n\n"
        "အောက်ပါ Button ကိုနှိပ်ပြီး Group ထဲထည့်ပါ။\n"
        "သို့မဟုတ် Group ထဲက Add Members နဲ့လည်းထည့်လို့ရပါတယ်။\n\n"
        "📌 Command များ:\n"
        "/groups - ထည့်ထားတဲ့ Group စာရင်းကြည့်ရန်\n"
        "/send_loop - Loop ပို့ရန်\n"
        "/stop_loop - Loop ရပ်ရန်",
        reply_markup=reply_markup
    )

async def groups(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ ခွင့်မပြုပါ။")
        return
    
    groups_list = user_groups.get(user_id, [])
    
    if not groups_list:
        await update.message.reply_text("📭 သင် Bot ထည့်ထားတဲ့ Group မရှိသေးပါ။")
        return
    
    message = "📋 သင် Bot ထည့်ထားတဲ့ Group များ:\n\n"
    for i, group in enumerate(groups_list, 1):
        message += f"{i}. {group['name']} - {group.get('link', 'Linkမရှိ')}\n"
    
    await update.message.reply_text(message)

async def send_loop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ ခွင့်မပြုပါ။")
        return
    
    groups_list = user_groups.get(user_id, [])
    
    if not groups_list:
        await update.message.reply_text("❌ သင် Bot ထည့်ထားတဲ့ Group မရှိပါ။ Group ထဲအရင်ထည့်ပါ။")
        return
    
    # Group စာရင်းပြပြီး ရွေးခိုင်းမယ်
    keyboard = []
    for group in groups_list:
        keyboard.append([InlineKeyboardButton(
            f"📢 {group['name']}", 
            callback_data=f"select_{group['id']}"
        )])
    keyboard.append([InlineKeyboardButton("✅ အားလုံးရွေးမယ်", callback_data="select_all")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "🎯 ပို့မယ့် Group ကိုရွေးပါ (သို့) အားလုံးရွေးပါ:\n\n"
        "ပြီးရင် ပို့ချင်တဲ့ Message (Text/Photo/Video/Sticker) ပို့ပါ။",
        reply_markup=reply_markup
    )
    
    # ရွေးထားတဲ့ Group တွေကို သိမ်းမယ်
    context.user_data['selecting_groups'] = True

async def stop_loop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ ခွင့်မပြုပါ။")
        return
    
    if user_id in active_loops:
        active_loops[user_id].cancel()
        del active_loops[user_id]
        await update.message.reply_text("⏹️ Loop ကိုရပ်လိုက်ပါပြီ။")
    else:
        await update.message.reply_text("ℹ️ လက်ရှိ Loop မရှိပါ။")

# ========== CALLBACK QUERY ==========

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    
    if not is_admin(user_id):
        await query.edit_message_text("❌ ခွင့်မပြုပါ။")
        return
    
    data = query.data
    groups_list = user_groups.get(user_id, [])
    
    if data == "select_all":
        context.user_data['selected_groups'] = [g['id'] for g in groups_list]
        await query.edit_message_text(
            f"✅ Group {len(groups_list)} ခုလုံးကိုရွေးပြီးပါပြီ။\n\n"
            "📤 ပို့ချင်တဲ့ Message ကိုပို့ပါ။"
        )
    elif data.startswith("select_"):
        group_id = int(data.split("_")[1])
        selected = context.user_data.get('selected_groups', [])
        
        if group_id in selected:
            selected.remove(group_id)
            status = "ဖြုတ်လိုက်ပါပြီ"
        else:
            selected.append(group_id)
            status = "ရွေးပြီးပါပြီ"
        
        context.user_data['selected_groups'] = selected
        
        # ပြန်ပြီး update လုပ်မယ်
        keyboard = []
        for group in groups_list:
            check = "✅ " if group['id'] in selected else ""
            keyboard.append([InlineKeyboardButton(
                f"{check}{group['name']}", 
                callback_data=f"select_{group['id']}"
            )])
        keyboard.append([InlineKeyboardButton("✅ အားလုံးရွေးမယ်", callback_data="select_all")])
        
        await query.edit_message_text(
            "🎯 ပို့မယ့် Group ကိုရွေးပါ:\n\n"
            "✅ ပါရင် ထည့်ပြီးသား၊ မပါရင် မထည့်ရသေးဘူး",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

# ========== MESSAGE HANDLER (Loop) ==========

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        return
    
    # ရွေးထားတဲ့ Group တွေရှိလား
    selected_groups = context.user_data.get('selected_groups', [])
    if not selected_groups:
        await update.message.reply_text("❌ ဦးဆုံး /send_loop နဲ့ Group ရွေးပါ။")
        return
    
    # Message ကို သိမ်းမယ်
    message_data = {
        'type': None,
        'data': None
    }
    
    if update.message.text:
        message_data['type'] = 'text'
        message_data['data'] = update.message.text
    elif update.message.photo:
        message_data['type'] = 'photo'
        message_data['data'] = update.message.photo[-1].file_id
    elif update.message.video:
        message_data['type'] = 'video'
        message_data['data'] = update.message.video.file_id
    elif update.message.sticker:
        message_data['type'] = 'sticker'
        message_data['data'] = update.message.sticker.file_id
    else:
        await update.message.reply_text("❌ ဒီ Message အမျိုးအစားကို မထောက်ပံ့ပါ။")
        return
    
    # Loop စမယ်
    if user_id in active_loops:
        active_loops[user_id].cancel()
    
    loop_targets[user_id] = selected_groups
    loop_messages[user_id] = message_data
    
    task = asyncio.create_task(send_loop_messages(user_id, context))
    active_loops[user_id] = task
    
    await update.message.reply_text(
        f"🔄 Loop စတင်ပါပြီ!\n"
        f"📤 Group {len(selected_groups)} ခုကို ပို့မယ်\n"
        f"⏱️ {LOOP_INTERVAL} စက္ကန့်ခြား ပို့မယ်\n"
        f"⏹️ ရပ်ရန် /stop_loop"
    )

# ========== LOOP FUNCTION ==========

async def send_loop_messages(user_id, context):
    try:
        while True:
            groups = loop_targets.get(user_id, [])
            message_data = loop_messages.get(user_id)
            
            if not groups or not message_data:
                break
            
            for group_id in groups:
                try:
                    if message_data['type'] == 'text':
                        await context.bot.send_message(
                            chat_id=group_id,
                            text=message_data['data']
                        )
                    elif message_data['type'] == 'photo':
                        await context.bot.send_photo(
                            chat_id=group_id,
                            photo=message_data['data']
                        )
                    elif message_data['type'] == 'video':
                        await context.bot.send_video(
                            chat_id=group_id,
                            video=message_data['data']
                        )
                    elif message_data['type'] == 'sticker':
                        await context.bot.send_sticker(
                            chat_id=group_id,
                            sticker=message_data['data']
                        )
                except Exception as e:
                    logger.error(f"Send error: {e}")
            
            await asyncio.sleep(LOOP_INTERVAL)
            
    except asyncio.CancelledError:
        logger.info(f"Loop cancelled for user {user_id}")
        raise
    except Exception as e:
        logger.error(f"Loop error: {e}")

# ========== GROUP JOIN HANDLER ==========

async def chat_member_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bot ကို Group ထဲထည့်ရင် ဒီ function အလုပ်လုပ်မယ်"""
    chat_member = update.chat_member
    if not chat_member:
        return
    
    # Bot ကို Group ထဲထည့်လိုက်ရင်
    if chat_member.new_chat_member.user.id == context.bot.id:
        chat = update.effective_chat
        group_name = chat.title or "Unknown Group"
        group_id = chat.id
        
        # Admin တွေကို notify လုပ်မယ်
        for admin_id in ADMIN_IDS:
            try:
                await context.bot.send_message(
                    chat_id=admin_id,
                    text=f"✅ Bot ကို Group ထဲထည့်ပြီးပါပြီ!\n"
                         f"📌 Group: {group_name}\n"
                         f"🆔 ID: {group_id}\n"
                         f"🔗 Link: {chat.invite_link or 'No link'}"
                )
            except:
                pass
        
        # User Groups ထဲသိမ်းမယ် (Admin အတွက်)
        for admin_id in ADMIN_IDS:
            if admin_id not in user_groups:
                user_groups[admin_id] = []
            
            # ထပ်မရှိဘူးဆိုရင် ထည့်
            if not any(g['id'] == group_id for g in user_groups[admin_id]):
                user_groups[admin_id].append({
                    'id': group_id,
                    'name': group_name,
                    'link': chat.invite_link or "No link"
                })

# ========== MAIN ==========

async def main():
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("groups", groups))
    application.add_handler(CommandHandler("send_loop", send_loop))
    application.add_handler(CommandHandler("stop_loop", stop_loop))
    
    # Callback & Message handlers
    application.add_handler(CallbackQueryHandler(button_callback))
    application.add_handler(MessageHandler(filters.ALL, handle_message))
    
    # Group join handler
    application.add_handler(ChatMemberHandler(chat_member_handler, ChatMemberHandler.CHAT_MEMBER))
    
    # Start bot
    await application.initialize()
    await application.start()
    await application.updater.start_polling()
    
    logger.info("Bot started!")
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())