"""GAMEZONE - Prototipo de escritorio en Python 3.
Ejecutar con: python gamezone.py
Usa tkinter (incluido normalmente con Python) y guarda datos en gamezone_datos.json.
"""
import json, os, random, hashlib, tkinter as tk
from tkinter import ttk, messagebox

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gamezone_datos.json")

class User:
    def __init__(self, username, password_hash, points=0):
        self.username, self.password_hash, self.points = username, password_hash, int(points)

class GameStorage:
    def __init__(self, filename=DATA_FILE):
        self.filename = filename
        self.users = self.load()
    def load(self):
        if not os.path.exists(self.filename): return {}
        try:
            with open(self.filename, encoding="utf-8") as f: raw = json.load(f)
            return {n: User(n, d.get("password_hash",""), d.get("points",0)) for n,d in raw.items()}
        except (OSError, ValueError, TypeError):
            return {}
    def save(self):
        data = {n: {"password_hash":u.password_hash, "points":u.points} for n,u in self.users.items()}
        with open(self.filename, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)
    def add_points(self, username, points):
        if username in self.users and points > 0:
            self.users[username].points += points
            self.save()

class AuthService:
    def hash_password(self, password):
        return hashlib.sha256(password.encode("utf-8")).hexdigest()
    def valid(self, username, password):
        return (3 <= len(username) <= 20 and
                all(c.isalnum() or c == "_" for c in username) and len(password) >= 4)
    def register(self, storage, username, password):
        if not self.valid(username, password):
            return False, "Usuario: 3-20 caracteres (letras, números o _). Contraseña: mínimo 4."
        if username in storage.users: return False, "Ese usuario ya existe."
        storage.users[username] = User(username, self.hash_password(password), 0)
        storage.save()
        return True, "Cuenta creada correctamente."
    def login(self, storage, username, password):
        user = storage.users.get(username)
        return bool(user and user.password_hash == self.hash_password(password))

class Game:
    def __init__(self, app): self.app = app
    def award(self, points):
        if points > 0: self.app.add_points(points)

class MemoryGame(Game):
    def start(self):
        self.values = ["🍎","🚀","🐱","⚽"] * 2
        random.shuffle(self.values)
        self.opened, self.matched, self.moves, self.locked = [], [], 0, False
        self.app.game_screen("Memoria", "Encuentra cuatro parejas. Cada pareja suma 10 puntos.")
        board = ttk.Frame(self.app.game_area); board.pack(pady=12)
        self.buttons = []
        for i in range(8):
            b = ttk.Button(board, text="?", width=8, command=lambda x=i:self.flip(x))
            b.grid(row=i//4, column=i%4, padx=5, pady=5); self.buttons.append(b)
        self.moves_label = ttk.Label(self.app.game_area, text="Movimientos: 0")
        self.moves_label.pack()
        ttk.Button(self.app.game_area, text="Reiniciar", command=self.start).pack(pady=8)
    def flip(self, i):
        if self.locked or i in self.opened or i in self.matched: return
        self.opened.append(i); self.buttons[i].config(text=self.values[i])
        if len(self.opened) == 2:
            self.moves += 1; self.moves_label.config(text=f"Movimientos: {self.moves}")
            a,b = self.opened
            if self.values[a] == self.values[b]:
                self.matched += [a,b]; self.opened = []; self.award(10)
                self.app.status("¡Pareja encontrada! +10 puntos.")
                if len(self.matched) == 8: self.app.status("¡Completaste Memoria! Ganaste 40 puntos.")
            else:
                self.locked = True; self.app.status("No coinciden. Intenta otra vez.")
                self.app.root.after(850, self.hide_cards)
    def hide_cards(self):
        for i in self.opened: self.buttons[i].config(text="?")
        self.opened, self.locked = [], False

class GuessGame(Game):
    def start(self):
        self.secret, self.tries, self.finished = random.randint(1,20), 0, False
        self.app.game_screen("Adivina el número", "Adivina un número del 1 al 20. Tienes cinco intentos.")
        self.entry = ttk.Entry(self.app.game_area, width=15); self.entry.pack(pady=8)
        ttk.Button(self.app.game_area, text="Probar", command=self.guess).pack()
        self.counter = ttk.Label(self.app.game_area, text="Intentos: 0 de 5"); self.counter.pack(pady=8)
        ttk.Button(self.app.game_area, text="Nuevo juego", command=self.start).pack()
    def guess(self):
        if self.finished: return
        try: value = int(self.entry.get())
        except ValueError:
            self.app.status("Escribe un número entero."); return
        if not 1 <= value <= 20:
            self.app.status("El número debe estar entre 1 y 20."); return
        self.tries += 1; self.counter.config(text=f"Intentos: {self.tries} de 5")
        if value == self.secret:
            points = max(10, 60 - (self.tries-1)*10)
            self.award(points); self.finished = True
            self.app.status(f"¡Correcto! Ganaste {points} puntos.")
        elif self.tries == 5:
            self.finished = True; self.app.status(f"Se acabaron los intentos. Era {self.secret}.")
        elif value < self.secret: self.app.status("El número secreto es mayor.")
        else: self.app.status("El número secreto es menor.")

class RockPaperScissorsGame(Game):
    def start(self):
        self.app.game_screen("Piedra, papel o tijera", "Victoria: 20 puntos | Empate: 10 | Derrota: 0")
        for choice in ("Piedra","Papel","Tijera"):
            ttk.Button(self.app.game_area, text=choice, command=lambda c=choice:self.play(c)).pack(pady=5)
    def play(self, choice):
        computer = random.choice(["Piedra","Papel","Tijera"])
        if choice == computer: points, result = 10, "Empate."
        elif (choice,computer) in (("Piedra","Tijera"),("Papel","Piedra"),("Tijera","Papel")):
            points, result = 20, "¡Ganaste!"
        else: points, result = 0, "Ganó la computadora."
        self.award(points)
        self.app.status(f"Tú: {choice}. Computadora: {computer}. {result} Puntos: {points}.")

class GameZoneApp:
    def __init__(self, root):
        self.root = root; root.title("GameZone - Plataforma de juegos")
        root.geometry("720x590"); root.minsize(600,480)
        self.storage, self.auth, self.current_user = GameStorage(), AuthService(), None
        self.memory, self.guess, self.rps = MemoryGame(self), GuessGame(self), RockPaperScissorsGame(self)
        style = ttk.Style()
        try: style.theme_use("clam")
        except tk.TclError: pass
        style.configure("Title.TLabel", font=("Arial",21,"bold"))
        header = ttk.Frame(root, padding=12); header.pack(fill="x")
        ttk.Label(header, text="GAMEZONE", style="Title.TLabel").pack(side="left")
        ttk.Button(header, text="Ingresar / Salir", command=self.auth_screen).pack(side="right", padx=3)
        ttk.Button(header, text="Clasificación", command=self.ranking).pack(side="right", padx=3)
        ttk.Button(header, text="Inicio", command=self.home).pack(side="right", padx=3)
        ttk.Separator(root).pack(fill="x")
        self.main = ttk.Frame(root, padding=22); self.main.pack(fill="both", expand=True)
        self.status_var = tk.StringVar(value="Bienvenido a GameZone.")
        ttk.Label(root, textvariable=self.status_var, relief="sunken", padding=7).pack(fill="x", side="bottom")
        self.home()
    def clear(self):
        for w in self.main.winfo_children(): w.destroy()
    def status(self, text): self.status_var.set(text)
    def game_screen(self, title, description):
        self.clear()
        ttk.Label(self.main, text=title, style="Title.TLabel").pack(pady=8)
        ttk.Button(self.main, text="Volver al catálogo", command=self.home).pack(anchor="e")
        self.game_area = ttk.Frame(self.main); self.game_area.pack(fill="both", expand=True, pady=10)
        ttk.Label(self.game_area, text=description).pack(pady=8)
    def home(self):
        self.clear()
        ttk.Label(self.main, text="¡Bienvenido a GameZone!", style="Title.TLabel").pack(pady=10)
        if self.current_user:
            text = f"Hola, {self.current_user}. Puntos acumulados: {self.storage.users[self.current_user].points}"
        else: text = "Inicia sesión o crea una cuenta para guardar tus puntos."
        ttk.Label(self.main, text=text).pack(pady=8)
        ttk.Label(self.main, text="Selecciona uno de nuestros tres juegos:").pack(pady=12)
        for label, command in (("Memoria",self.start_memory),("Adivina el número",self.start_guess),("Piedra, papel o tijera",self.start_rps)):
            ttk.Button(self.main, text=label, command=command, width=28).pack(pady=6)
        ttk.Label(self.main, text="Los puntos se acumulan y aparecen en la clasificación.").pack(pady=15)
    def auth_screen(self):
        if self.current_user:
            old = self.current_user; self.current_user = None; self.home()
            self.status(f"Sesión cerrada para {old}."); return
        self.clear()
        ttk.Label(self.main, text="Acceso a GameZone", style="Title.TLabel").pack(pady=10)
        form = ttk.Frame(self.main); form.pack(pady=12)
        ttk.Label(form, text="Nombre de usuario:").grid(row=0,column=0,padx=5,pady=6,sticky="e")
        username = ttk.Entry(form,width=26); username.grid(row=0,column=1,pady=6)
        ttk.Label(form, text="Contraseña:").grid(row=1,column=0,padx=5,pady=6,sticky="e")
        password = ttk.Entry(form,width=26,show="*"); password.grid(row=1,column=1,pady=6)
        def login():
            name, secret = username.get().strip(), password.get()
            if self.auth.login(self.storage,name,secret):
                self.current_user=name; self.home(); self.status(f"Bienvenido, {name}.")
            else: messagebox.showerror("Error","Usuario o contraseña incorrectos.")
        def register():
            ok,msg = self.auth.register(self.storage,username.get().strip(),password.get())
            if ok:
                self.current_user=username.get().strip(); self.home(); self.status(msg)
            else: messagebox.showwarning("Datos no válidos",msg)
        buttons=ttk.Frame(self.main); buttons.pack(pady=8)
        ttk.Button(buttons,text="Iniciar sesión",command=login).pack(side="left",padx=5)
        ttk.Button(buttons,text="Crear cuenta",command=register).pack(side="left",padx=5)
        ttk.Label(self.main,text="Usuario de 3 a 20 caracteres; contraseña de mínimo 4.").pack(pady=8)
    def require_login(self):
        if self.current_user: return True
        messagebox.showinfo("Inicia sesión","Primero debes iniciar sesión o crear una cuenta.")
        self.auth_screen(); return False
    def start_memory(self):
        if self.require_login(): self.memory.start()
    def start_guess(self):
        if self.require_login(): self.guess.start()
    def start_rps(self):
        if self.require_login(): self.rps.start()
    def add_points(self, points):
        if self.current_user: self.storage.add_points(self.current_user,points)
    def ranking(self):
        self.clear()
        ttk.Label(self.main,text="Tabla de clasificación",style="Title.TLabel").pack(pady=10)
        ttk.Label(self.main,text="Jugadores ordenados por puntos acumulados.").pack(pady=5)
        table=ttk.Treeview(self.main,columns=("pos","name","points"),show="headings",height=12)
        for col,title,width in (("pos","Posición",100),("name","Jugador",250),("points","Puntos",140)):
            table.heading(col,text=title); table.column(col,width=width,anchor="center")
        table.pack(fill="x",pady=12)
        users=sorted(self.storage.users.values(),key=lambda u:u.points,reverse=True)
        if not users: table.insert("","end",values=("-", "No hay jugadores", 0))
        for i,user in enumerate(users,1): table.insert("","end",values=(i,user.username,user.points))
        ttk.Button(self.main,text="Volver al catálogo",command=self.home).pack(pady=8)

def main():
    root=tk.Tk()
    GameZoneApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
