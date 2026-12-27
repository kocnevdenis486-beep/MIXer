import os, sqlite3, asyncio, logging
from datetime import datetime
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, CallbackQuery

load_dotenv()
TOKEN=os.getenv("BOT_TOKEN","")
WEBAPP_URL=os.getenv("WEBAPP_URL","")
if not TOKEN: raise RuntimeError("Заполни BOT_TOKEN в .env")
logging.basicConfig(level=logging.INFO)
bot=Bot(TOKEN); dp=Dispatcher()
def conn():
 c=sqlite3.connect("goals.db")
 c.execute("CREATE TABLE IF NOT EXISTS goals(id INTEGER PRIMARY KEY,user_id INTEGER,title TEXT,done INTEGER DEFAULT 0,created TEXT)")
 c.commit(); return c
def kb():
 rows=[]
 if WEBAPP_URL.startswith("https://"): rows.append([InlineKeyboardButton(text="✨ Открыть карту желаний",web_app=WebAppInfo(url=WEBAPP_URL))])
 rows += [[InlineKeyboardButton(text="📋 Мои цели",callback_data="goals")],[InlineKeyboardButton(text="➕ Как добавить цель",callback_data="hint")]]
 return InlineKeyboardMarkup(inline_keyboard=rows)
@dp.message(CommandStart())
async def start(m:Message):
 await m.answer("Привет! ✨ Я помогу собрать карту желаний и превратить мечты в небольшие шаги.\n\nНапиши цель обычным сообщением или открой приложение.",reply_markup=kb())
@dp.message(Command("help"))
async def help_(m): await m.answer("/start — меню\n/app — открыть приложение\n/add Текст — добавить цель\n/goals — список целей\n/done ID — отметить выполненной")
@dp.message(Command("app"))
async def app(m):
 if WEBAPP_URL.startswith("https://"): await m.answer("Открывай свою карту ✨",reply_markup=kb())
 else: await m.answer("Сначала укажи HTTPS-ссылку в WEBAPP_URL в файле .env.")
async def add(user_id,title):
 c=conn(); c.execute("INSERT INTO goals(user_id,title,created) VALUES(?,?,?)",(user_id,title,datetime.now().isoformat())); c.commit(); c.close()
@dp.message(Command("add"))
async def add_cmd(m):
 title=m.text.partition(" ")[2].strip()
 if not title: return await m.answer("Напиши так: /add Выучить английский")
 await add(m.from_user.id,title); await m.answer(f"✨ Добавил цель «{title}». Какой маленький шаг приблизит тебя к ней?")
@dp.message(Command("goals"))
async def goals(m):
 c=conn(); rows=c.execute("SELECT id,title,done FROM goals WHERE user_id=? ORDER BY id DESC",(m.from_user.id,)).fetchall(); c.close()
 await m.answer("Пока целей нет. Напиши /add Название цели." if not rows else "📋 Твои цели:\n"+"\n".join(f"{'✅' if d else '▫️'} #{i} {t}" for i,t,d in rows))
@dp.message(Command("done"))
async def done(m):
 raw=m.text.partition(" ")[2].strip()
 if not raw.isdigit(): return await m.answer("Укажи ID: /done 2")
 c=conn(); cur=c.execute("UPDATE goals SET done=1 WHERE id=? AND user_id=?",(int(raw),m.from_user.id)); c.commit(); c.close()
 await m.answer("🎉 Цель отмечена выполненной!" if cur.rowcount else "Не нашёл цель с таким ID. Используй /goals.")
@dp.callback_query(F.data=="goals")
async def cb_goals(q:CallbackQuery):
 await goals(q.message); await q.answer()
@dp.callback_query(F.data=="hint")
async def cb_hint(q): await q.message.answer("Напиши /add и название цели. Например: /add Съездить в Японию"); await q.answer()
@dp.message(F.text)
async def chat(m):
 s=m.text.strip(); low=s.lower()
 for prefix in ("добавь цель:","добавить цель:","хочу ","моя цель:"):
  if low.startswith(prefix):
   title=s[len(prefix):].strip()
   if title:
    await add(m.from_user.id,title); return await m.answer(f"Записал: «{title}» 🌱 Какой самый первый небольшой шаг?")
 if any(x in low for x in ("привет","здравствуй","хай")): return await m.answer("Привет! 🌟 Какую мечту добавим на карту?")
 if any(x in low for x in ("спасибо","спс")): return await m.answer("Всегда пожалуйста! Маленькие шаги тоже приближают к цели 💜")
 if any(x in low for x in ("грустно","не получается","не выходит")): return await m.answer("Не обязательно справляться со всем сразу. Давай выберем один небольшой и посильный шаг.")
 await m.answer("Я тебя услышал 💜 Можешь написать «Добавь цель: ...», посмотреть /goals или открыть /app.")
async def main():
 conn().close(); await dp.start_polling(bot)
if __name__=="__main__": asyncio.run(main())
