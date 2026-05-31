from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import sqlite3
from pydantic import BaseModel

app = FastAPI()

DB_NAME = "books.db"


# Создаём базу данных
def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT, author TEXT, year INTEGER, genre TEXT, copies INTEGER
            )
        """)
        cur = conn.execute("SELECT COUNT(*) FROM books")
        if cur.fetchone()[0] == 0:
            books = [
                ("Война и мир", "Толстой Л.Н.", 1869, "Роман", 5),
                ("Преступление и наказание", "Достоевский Ф.М.", 1866, "Роман", 3),
                ("Мастер и Маргарита", "Булгаков М.А.", 1967, "Роман", 7),
                ("Детство", "Толстой Л.Н.", 1852, "Повесть", 2),
            ]
            for b in books:
                conn.execute("INSERT INTO books (title, author, year, genre, copies) VALUES (?,?,?,?,?)", b)
            conn.commit()


init_db()


class BookIn(BaseModel):
    title: str
    author: str
    year: int
    genre: str
    copies: int


@app.get("/api/books")
def get_books():
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute("SELECT * FROM books").fetchall()]


@app.post("/api/books")
def create_book(book: BookIn):
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.execute(
            "INSERT INTO books (title, author, year, genre, copies) VALUES (?,?,?,?,?)",
            (book.title, book.author, book.year, book.genre, book.copies)
        )
        conn.commit()
        return {"id": cur.lastrowid, **book.dict()}


@app.put("/api/books/{bid}")
def update_book(bid: int, book: BookIn):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute(
            "UPDATE books SET title=?, author=?, year=?, genre=?, copies=? WHERE id=?",
            (book.title, book.author, book.year, book.genre, book.copies, bid)
        )
        conn.commit()
        return {"ok": True}


@app.delete("/api/books/{bid}")
def delete_book(bid: int):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("DELETE FROM books WHERE id=?", (bid,))
        conn.commit()
        return {"ok": True}


# ГЛАВНАЯ СТРАНИЦА — ВЕСЬ HTML ПРЯМО ЗДЕСЬ (без шаблонизатора)
@app.get("/", response_class=HTMLResponse)
def home():
    return """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Книжный каталог - Пенязь</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: Arial, sans-serif; background: #FFF9F0; padding: 20px; }
        h1 { background: #E67E22; padding: 20px; border-radius: 16px; color: white; margin-bottom: 20px; }
        button { background: #E67E22; color: white; border: none; padding: 8px 16px; border-radius: 8px; cursor: pointer; margin: 5px; }
        input, select { padding: 8px; margin: 5px; border: 1px solid #E67E22; border-radius: 8px; }
        table { width: 100%; background: white; border-collapse: collapse; margin-top: 20px; }
        th { background: #FDF2E9; padding: 10px; text-align: left; }
        td { padding: 8px; border-bottom: 1px solid #FAD7A1; }
        .modal { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.5); justify-content: center; align-items: center; }
        .modal-content { background: white; padding: 20px; border-radius: 16px; width: 350px; }
        .close { float: right; font-size: 24px; cursor: pointer; }
    </style>
</head>
<body>

<h1>📚 Система управления книжным каталогом</h1>
<p>Студент: Пенязь | Группа: ИСП(спо)-209-1</p>

<div style="display: flex; gap: 10px; margin: 20px 0; flex-wrap: wrap;">
    <input type="text" id="search" placeholder="Поиск по названию">
    <input type="text" id="authorFilter" placeholder="Фильтр по автору">
    <input type="text" id="genreFilter" placeholder="Фильтр по жанру">
    <select id="sort">
        <option value="title">Сортировка по названию</option>
        <option value="author">Сортировка по автору</option>
        <option value="year">Сортировка по году</option>
    </select>
    <button id="addBtn">+ Добавить книгу</button>
</div>

<div style="display: flex; gap: 20px; margin-bottom: 20px; flex-wrap: wrap;">
    <div style="background: white; padding: 15px; border-radius: 12px; flex:1; text-align:center">📚 Всего книг: <span id="totalBooks">0</span></div>
    <div style="background: white; padding: 15px; border-radius: 12px; flex:1; text-align:center">🔢 Всего экз.: <span id="totalCopies">0</span></div>
    <div style="background: white; padding: 15px; border-radius: 12px; flex:1; text-align:center">📖 Жанров: <span id="totalGenres">0</span></div>
    <div style="background: white; padding: 15px; border-radius: 12px; flex:1; text-align:center">✍️ Авторов: <span id="totalAuthors">0</span></div>
</div>

<table id="booksTable">
    <thead><tr><th>Название</th><th>Автор</th><th>Год</th><th>Жанр</th><th>Копии</th><th></th></tr></thead>
    <tbody id="booksBody"></tbody>
</table>

<div id="modal" class="modal">
    <div class="modal-content">
        <span class="close" onclick="closeModal()">&times;</span>
        <h2 id="modalTitle">Добавление книги</h2>
        <input type="hidden" id="bookId">
        <input type="text" id="title" placeholder="Название"><br>
        <input type="text" id="author" placeholder="Автор"><br>
        <input type="number" id="year" placeholder="Год"><br>
        <input type="text" id="genre" placeholder="Жанр"><br>
        <input type="number" id="copies" placeholder="Количество"><br>
        <button onclick="saveBook()">Сохранить</button>
        <button onclick="closeModal()">Отмена</button>
    </div>
</div>

<script>
const API = '/api/books';
let books = [];

async function load() {
    const res = await fetch(API);
    books = await res.json();
    render();
}

function render() {
    let filtered = books.filter(b => 
        b.title.toLowerCase().includes(document.getElementById('search').value.toLowerCase()) &&
        b.author.toLowerCase().includes(document.getElementById('authorFilter').value.toLowerCase()) &&
        b.genre.toLowerCase().includes(document.getElementById('genreFilter').value.toLowerCase())
    );
    const sortBy = document.getElementById('sort').value;
    if (sortBy === 'title') filtered.sort((a,b)=>a.title.localeCompare(b.title));
    if (sortBy === 'author') filtered.sort((a,b)=>a.author.localeCompare(b.author));
    if (sortBy === 'year') filtered.sort((a,b)=>a.year - b.year);

    document.getElementById('booksBody').innerHTML = filtered.map(b => `
        <tr>
            <td>${b.title}</td>
            <td>${b.author}</td>
            <td>${b.year}</td>
            <td>${b.genre}</td>
            <td>${b.copies}</td>
            <td>
                <button onclick="edit(${b.id})">✏️</button>
                <button onclick="del(${b.id})">🗑️</button>
            </td>
        </tr>
    `).join('');

    document.getElementById('totalBooks').innerText = books.length;
    document.getElementById('totalCopies').innerText = books.reduce((s,b)=>s+b.copies,0);
    document.getElementById('totalGenres').innerText = new Set(books.map(b=>b.genre)).size;
    document.getElementById('totalAuthors').innerText = new Set(books.map(b=>b.author)).size;
}

async function add(book) {
    await fetch(API, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(book) });
    await load();
}

async function upd(id, book) {
    await fetch(`${API}/${id}`, { method: 'PUT', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(book) });
    await load();
}

async function del(id) {
    if (confirm('Удалить книгу?')) {
        await fetch(`${API}/${id}`, { method: 'DELETE' });
        await load();
    }
}

function openAdd() {
    document.getElementById('modalTitle').innerText = 'Добавление книги';
    document.getElementById('bookId').value = '';
    document.getElementById('title').value = '';
    document.getElementById('author').value = '';
    document.getElementById('year').value = '';
    document.getElementById('genre').value = '';
    document.getElementById('copies').value = '';
    document.getElementById('modal').style.display = 'flex';
}

async function edit(id) {
    const b = books.find(b => b.id === id);
    document.getElementById('modalTitle').innerText = 'Редактирование книги';
    document.getElementById('bookId').value = b.id;
    document.getElementById('title').value = b.title;
    document.getElementById('author').value = b.author;
    document.getElementById('year').value = b.year;
    document.getElementById('genre').value = b.genre;
    document.getElementById('copies').value = b.copies;
    document.getElementById('modal').style.display = 'flex';
}

function closeModal() {
    document.getElementById('modal').style.display = 'none';
}

async function saveBook() {
    const id = document.getElementById('bookId').value;
    const book = {
        title: document.getElementById('title').value,
        author: document.getElementById('author').value,
        year: parseInt(document.getElementById('year').value),
        genre: document.getElementById('genre').value,
        copies: parseInt(document.getElementById('copies').value)
    };
    if (id) await upd(parseInt(id), book);
    else await add(book);
    closeModal();
}

document.getElementById('search').addEventListener('input', render);
document.getElementById('authorFilter').addEventListener('input', render);
document.getElementById('genreFilter').addEventListener('input', render);
document.getElementById('sort').addEventListener('change', render);
document.getElementById('addBtn').onclick = openAdd;

load();
</script>

</body>
</html>
    """