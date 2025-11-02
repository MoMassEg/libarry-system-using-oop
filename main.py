"""
Advanced Library Management System
A comprehensive OOP-based library management system with multiple design patterns
"""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from enum import Enum
from typing import List, Dict, Optional, Set
import json
import os
from dataclasses import dataclass, field
import hashlib


# ==================== ENUMS ====================
class BookStatus(Enum):
    AVAILABLE = "Available"
    BORROWED = "Borrowed"
    RESERVED = "Reserved"
    MAINTENANCE = "Maintenance"


class UserRole(Enum):
    ADMIN = "Admin"
    LIBRARIAN = "Librarian"
    MEMBER = "Member"


class TransactionType(Enum):
    BORROW = "Borrow"
    RETURN = "Return"
    RESERVE = "Reserve"
    FINE_PAID = "Fine Paid"


# ==================== EXCEPTIONS ====================
class LibraryException(Exception):
    """Base exception for library errors"""
    pass


class BookNotAvailableException(LibraryException):
    """Raised when a book is not available"""
    pass


class UserNotFoundException(LibraryException):
    """Raised when user is not found"""
    pass


class InsufficientPermissionException(LibraryException):
    """Raised when user lacks permission"""
    pass


# ==================== ABSTRACT BASE CLASSES ====================
class Person(ABC):
    """Abstract base class for all persons in the system"""
    
    def __init__(self, person_id: str, name: str, email: str, phone: str):
        self._person_id = person_id
        self._name = name
        self._email = email
        self._phone = phone
    
    @property
    def person_id(self):
        return self._person_id
    
    @property
    def name(self):
        return self._name
    
    @abstractmethod
    def get_info(self) -> str:
        """Return person information"""
        pass
    
    @abstractmethod
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization"""
        pass


class Book(ABC):
    """Abstract base class for all books"""
    
    def __init__(self, isbn: str, title: str, author: str, publication_year: int, 
                 copies: int = 1):
        self._isbn = isbn
        self._title = title
        self._author = author
        self._publication_year = publication_year
        self._total_copies = copies
        self._available_copies = copies
        self._status = BookStatus.AVAILABLE
        self._reserved_by: Set[str] = set()
    
    @property
    def isbn(self):
        return self._isbn
    
    @property
    def title(self):
        return self._title
    
    @property
    def available_copies(self):
        return self._available_copies
    
    def is_available(self) -> bool:
        return self._available_copies > 0
    
    def borrow(self):
        if not self.is_available():
            raise BookNotAvailableException(f"Book '{self._title}' is not available")
        self._available_copies -= 1
        if self._available_copies == 0:
            self._status = BookStatus.BORROWED
    
    def return_book(self):
        self._available_copies += 1
        if self._available_copies > 0:
            self._status = BookStatus.AVAILABLE
    
    @abstractmethod
    def get_book_type(self) -> str:
        """Return the type of book"""
        pass
    
    @abstractmethod
    def get_borrowing_period(self) -> int:
        """Return borrowing period in days"""
        pass
    
    def get_info(self) -> str:
        return (f"[{self.get_book_type()}] {self._title} by {self._author} "
                f"(ISBN: {self._isbn}) - {self._available_copies}/{self._total_copies} available")
    
    def to_dict(self) -> dict:
        return {
            'isbn': self._isbn,
            'title': self._title,
            'author': self._author,
            'publication_year': self._publication_year,
            'total_copies': self._total_copies,
            'available_copies': self._available_copies,
            'status': self._status.value,
            'type': self.get_book_type(),
            'reserved_by': list(self._reserved_by)
        }


# ==================== CONCRETE BOOK TYPES ====================
class FictionBook(Book):
    """Fiction books with standard borrowing period"""
    
    def __init__(self, isbn: str, title: str, author: str, publication_year: int, 
                 genre: str, copies: int = 1):
        super().__init__(isbn, title, author, publication_year, copies)
        self.genre = genre
    
    def get_book_type(self) -> str:
        return "Fiction"
    
    def get_borrowing_period(self) -> int:
        return 14  # 14 days for fiction


class NonFictionBook(Book):
    """Non-fiction books with extended borrowing period"""
    
    def __init__(self, isbn: str, title: str, author: str, publication_year: int, 
                 subject: str, copies: int = 1):
        super().__init__(isbn, title, author, publication_year, copies)
        self.subject = subject
    
    def get_book_type(self) -> str:
        return "Non-Fiction"
    
    def get_borrowing_period(self) -> int:
        return 21  # 21 days for non-fiction


class ReferenceBook(Book):
    """Reference books that cannot be borrowed for long periods"""
    
    def __init__(self, isbn: str, title: str, author: str, publication_year: int, 
                 reference_type: str, copies: int = 1):
        super().__init__(isbn, title, author, publication_year, copies)
        self.reference_type = reference_type
    
    def get_book_type(self) -> str:
        return "Reference"
    
    def get_borrowing_period(self) -> int:
        return 7  # 7 days for reference books


# ==================== USER CLASSES ====================
class User(Person):
    """Concrete user class with authentication"""
    
    def __init__(self, person_id: str, name: str, email: str, phone: str, 
                 password: str, role: UserRole = UserRole.MEMBER):
        super().__init__(person_id, name, email, phone)
        self._password_hash = self._hash_password(password)
        self._role = role
        self._borrowed_books: List[str] = []
        self._reserved_books: List[str] = []
        self._transaction_history: List['Transaction'] = []
        self._total_fines = 0.0
    
    @staticmethod
    def _hash_password(password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, password: str) -> bool:
        return self._password_hash == self._hash_password(password)
    
    @property
    def role(self):
        return self._role
    
    @property
    def borrowed_books(self):
        return self._borrowed_books.copy()
    
    def add_borrowed_book(self, isbn: str):
        self._borrowed_books.append(isbn)
    
    def remove_borrowed_book(self, isbn: str):
        if isbn in self._borrowed_books:
            self._borrowed_books.remove(isbn)
    
    def add_fine(self, amount: float):
        self._total_fines += amount
    
    def pay_fine(self, amount: float) -> float:
        paid = min(amount, self._total_fines)
        self._total_fines -= paid
        return paid
    
    def get_info(self) -> str:
        return (f"User: {self._name} (ID: {self._person_id}) - {self._role.value}\n"
                f"Email: {self._email} | Phone: {self._phone}\n"
                f"Borrowed Books: {len(self._borrowed_books)} | Fines: ${self._total_fines:.2f}")
    
    def to_dict(self) -> dict:
        return {
            'person_id': self._person_id,
            'name': self._name,
            'email': self._email,
            'phone': self._phone,
            'password_hash': self._password_hash,
            'role': self._role.value,
            'borrowed_books': self._borrowed_books,
            'reserved_books': self._reserved_books,
            'total_fines': self._total_fines
        }


# ==================== TRANSACTION RECORD ====================
@dataclass
class Transaction:
    """Transaction record using dataclass"""
    transaction_id: str
    user_id: str
    isbn: str
    transaction_type: TransactionType
    timestamp: datetime = field(default_factory=datetime.now)
    due_date: Optional[datetime] = None
    return_date: Optional[datetime] = None
    fine_amount: float = 0.0
    
    def to_dict(self) -> dict:
        return {
            'transaction_id': self.transaction_id,
            'user_id': self.user_id,
            'isbn': self.isbn,
            'transaction_type': self.transaction_type.value,
            'timestamp': self.timestamp.isoformat(),
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'return_date': self.return_date.isoformat() if self.return_date else None,
            'fine_amount': self.fine_amount
        }


# ==================== OBSERVER PATTERN ====================
class Observer(ABC):
    """Observer interface for notification system"""
    
    @abstractmethod
    def update(self, message: str):
        pass


class NotificationService(Observer):
    """Concrete observer for notifications"""
    
    def __init__(self):
        self.notifications: List[str] = []
    
    def update(self, message: str):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        notification = f"[{timestamp}] {message}"
        self.notifications.append(notification)
        print(f"\n📧 NOTIFICATION: {message}")
    
    def get_recent_notifications(self, count: int = 5) -> List[str]:
        return self.notifications[-count:]


# ==================== SINGLETON LIBRARY SYSTEM ====================
class LibrarySystem:
    """Singleton library management system"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._books: Dict[str, Book] = {}
        self._users: Dict[str, User] = {}
        self._transactions: List[Transaction] = []
        self._current_user: Optional[User] = None
        self._transaction_counter = 0
        self._observers: List[Observer] = []
        self._notification_service = NotificationService()
        self.attach_observer(self._notification_service)
        self._initialized = True
        self._data_file = "library_data.json"
    
    # Observer pattern methods
    def attach_observer(self, observer: Observer):
        self._observers.append(observer)
    
    def notify_observers(self, message: str):
        for observer in self._observers:
            observer.update(message)
    
    # User management
    def register_user(self, user_id: str, name: str, email: str, phone: str, 
                     password: str, role: UserRole = UserRole.MEMBER) -> bool:
        if user_id in self._users:
            print(f"❌ User ID '{user_id}' already exists!")
            return False
        
        user = User(user_id, name, email, phone, password, role)
        self._users[user_id] = user
        self.notify_observers(f"New user registered: {name} ({role.value})")
        return True
    
    def login(self, user_id: str, password: str) -> bool:
        if user_id not in self._users:
            print("❌ User not found!")
            return False
        
        user = self._users[user_id]
        if user.verify_password(password):
            self._current_user = user
            print(f"✅ Welcome, {user.name}!")
            return True
        else:
            print("❌ Invalid password!")
            return False
    
    def logout(self):
        if self._current_user:
            print(f"👋 Goodbye, {self._current_user.name}!")
            self._current_user = None
    
    def require_login(self):
        if not self._current_user:
            raise InsufficientPermissionException("Please login first!")
    
    def require_role(self, required_role: UserRole):
        self.require_login()
        if self._current_user.role != required_role and self._current_user.role != UserRole.ADMIN:
            raise InsufficientPermissionException(f"This action requires {required_role.value} privileges!")
    
    # Book management
    def add_book(self, book: Book) -> bool:
        self.require_role(UserRole.LIBRARIAN)
        
        if book.isbn in self._books:
            print(f"❌ Book with ISBN '{book.isbn}' already exists!")
            return False
        
        self._books[book.isbn] = book
        self.notify_observers(f"New book added: {book.title}")
        print(f"✅ Book '{book.title}' added successfully!")
        return True
    
    def search_books(self, query: str, search_by: str = "title") -> List[Book]:
        query = query.lower()
        results = []
        
        for book in self._books.values():
            if search_by == "title" and query in book._title.lower():
                results.append(book)
            elif search_by == "author" and query in book._author.lower():
                results.append(book)
            elif search_by == "isbn" and query in book._isbn.lower():
                results.append(book)
        
        return results
    
    def display_all_books(self):
        if not self._books:
            print("📚 No books in the library.")
            return
        
        print("\n" + "="*80)
        print("📚 LIBRARY CATALOG")
        print("="*80)
        
        for book in sorted(self._books.values(), key=lambda b: b.title):
            print(book.get_info())
    
    # Borrowing system
    def borrow_book(self, isbn: str) -> bool:
        self.require_login()
        
        if isbn not in self._books:
            print("❌ Book not found!")
            return False
        
        book = self._books[isbn]
        user = self._current_user
        
        if not book.is_available():
            print(f"❌ '{book.title}' is not currently available.")
            return False
        
        if len(user.borrowed_books) >= 5:
            print("❌ You have reached the maximum borrowing limit (5 books)!")
            return False
        
        try:
            book.borrow()
            user.add_borrowed_book(isbn)
            
            # Create transaction
            self._transaction_counter += 1
            due_date = datetime.now() + timedelta(days=book.get_borrowing_period())
            transaction = Transaction(
                transaction_id=f"T{self._transaction_counter:05d}",
                user_id=user.person_id,
                isbn=isbn,
                transaction_type=TransactionType.BORROW,
                due_date=due_date
            )
            self._transactions.append(transaction)
            
            self.notify_observers(f"{user.name} borrowed '{book.title}'")
            print(f"✅ You have borrowed '{book.title}'")
            print(f"📅 Due date: {due_date.strftime('%Y-%m-%d')}")
            return True
            
        except BookNotAvailableException as e:
            print(f"❌ {str(e)}")
            return False
    
    def return_book(self, isbn: str) -> bool:
        self.require_login()
        
        if isbn not in self._books:
            print("❌ Book not found!")
            return False
        
        book = self._books[isbn]
        user = self._current_user
        
        if isbn not in user.borrowed_books:
            print("❌ You haven't borrowed this book!")
            return False
        
        # Find the borrow transaction
        borrow_transaction = None
        for trans in reversed(self._transactions):
            if (trans.user_id == user.person_id and 
                trans.isbn == isbn and 
                trans.transaction_type == TransactionType.BORROW and
                trans.return_date is None):
                borrow_transaction = trans
                break
        
        if borrow_transaction:
            return_date = datetime.now()
            borrow_transaction.return_date = return_date
            
            # Calculate fine if overdue
            if return_date > borrow_transaction.due_date:
                days_overdue = (return_date - borrow_transaction.due_date).days
                fine = days_overdue * 0.50  # $0.50 per day
                user.add_fine(fine)
                borrow_transaction.fine_amount = fine
                print(f"⚠️  Book is {days_overdue} days overdue. Fine: ${fine:.2f}")
        
        book.return_book()
        user.remove_borrowed_book(isbn)
        
        # Create return transaction
        self._transaction_counter += 1
        transaction = Transaction(
            transaction_id=f"T{self._transaction_counter:05d}",
            user_id=user.person_id,
            isbn=isbn,
            transaction_type=TransactionType.RETURN
        )
        self._transactions.append(transaction)
        
        self.notify_observers(f"{user.name} returned '{book.title}'")
        print(f"✅ You have returned '{book.title}'")
        return True
    
    def view_borrowed_books(self):
        self.require_login()
        
        user = self._current_user
        if not user.borrowed_books:
            print("📚 You have no borrowed books.")
            return
        
        print("\n" + "="*80)
        print("📚 YOUR BORROWED BOOKS")
        print("="*80)
        
        for isbn in user.borrowed_books:
            if isbn in self._books:
                book = self._books[isbn]
                
                # Find due date
                for trans in reversed(self._transactions):
                    if (trans.user_id == user.person_id and 
                        trans.isbn == isbn and 
                        trans.transaction_type == TransactionType.BORROW and
                        trans.return_date is None):
                        days_left = (trans.due_date - datetime.now()).days
                        status = "⚠️  OVERDUE" if days_left < 0 else f"✓ {days_left} days left"
                        print(f"{book.get_info()} - Due: {trans.due_date.strftime('%Y-%m-%d')} ({status})")
                        break
    
    def view_transaction_history(self):
        self.require_login()
        
        user_transactions = [t for t in self._transactions if t.user_id == self._current_user.person_id]
        
        if not user_transactions:
            print("📜 No transaction history.")
            return
        
        print("\n" + "="*80)
        print("📜 TRANSACTION HISTORY")
        print("="*80)
        
        for trans in reversed(user_transactions[-10:]):  # Last 10 transactions
            book_title = self._books[trans.isbn].title if trans.isbn in self._books else "Unknown"
            print(f"[{trans.transaction_id}] {trans.transaction_type.value} - '{book_title}'")
            print(f"   Date: {trans.timestamp.strftime('%Y-%m-%d %H:%M')}")
            if trans.fine_amount > 0:
                print(f"   Fine: ${trans.fine_amount:.2f}")
    
    # Fine management
    def pay_fines(self, amount: float):
        self.require_login()
        
        user = self._current_user
        if user._total_fines == 0:
            print("✅ You have no outstanding fines!")
            return
        
        paid = user.pay_fine(amount)
        
        # Create transaction
        self._transaction_counter += 1
        transaction = Transaction(
            transaction_id=f"T{self._transaction_counter:05d}",
            user_id=user.person_id,
            isbn="N/A",
            transaction_type=TransactionType.FINE_PAID,
            fine_amount=paid
        )
        self._transactions.append(transaction)
        
        print(f"✅ Paid ${paid:.2f}. Remaining balance: ${user._total_fines:.2f}")
    
    # Data persistence
    def save_data(self):
        data = {
            'books': [book.to_dict() for book in self._books.values()],
            'users': [user.to_dict() for user in self._users.values()],
            'transactions': [trans.to_dict() for trans in self._transactions],
            'transaction_counter': self._transaction_counter
        }
        
        try:
            with open(self._data_file, 'w') as f:
                json.dump(data, f, indent=2)
            print("✅ Data saved successfully!")
        except Exception as e:
            print(f"❌ Error saving data: {str(e)}")
    
    def load_data(self):
        if not os.path.exists(self._data_file):
            print("ℹ️  No saved data found. Starting fresh.")
            return
        
        try:
            with open(self._data_file, 'r') as f:
                data = json.load(f)
            
            # Load books
            for book_data in data.get('books', []):
                book_type = book_data['type']
                if book_type == 'Fiction':
                    book = FictionBook(
                        book_data['isbn'], book_data['title'], book_data['author'],
                        book_data['publication_year'], '', book_data['total_copies']
                    )
                elif book_type == 'Non-Fiction':
                    book = NonFictionBook(
                        book_data['isbn'], book_data['title'], book_data['author'],
                        book_data['publication_year'], '', book_data['total_copies']
                    )
                else:
                    book = ReferenceBook(
                        book_data['isbn'], book_data['title'], book_data['author'],
                        book_data['publication_year'], '', book_data['total_copies']
                    )
                
                book._available_copies = book_data['available_copies']
                self._books[book.isbn] = book
            
            # Load users (simplified - password hash is preserved)
            for user_data in data.get('users', []):
                user = User.__new__(User)
                user._person_id = user_data['person_id']
                user._name = user_data['name']
                user._email = user_data['email']
                user._phone = user_data['phone']
                user._password_hash = user_data['password_hash']
                user._role = UserRole(user_data['role'])
                user._borrowed_books = user_data['borrowed_books']
                user._reserved_books = user_data.get('reserved_books', [])
                user._total_fines = user_data['total_fines']
                user._transaction_history = []
                self._users[user.person_id] = user
            
            self._transaction_counter = data.get('transaction_counter', 0)
            
            print("✅ Data loaded successfully!")
            
        except Exception as e:
            print(f"❌ Error loading data: {str(e)}")


# ==================== CONSOLE INTERFACE ====================
class LibraryConsole:
    """Interactive console interface"""
    
    def __init__(self):
        self.library = LibrarySystem()
        self.library.load_data()
    
    def display_menu(self):
        if not self.library._current_user:
            print("\n" + "="*80)
            print("🏛️  ADVANCED LIBRARY MANAGEMENT SYSTEM")
            print("="*80)
            print("1. Login")
            print("2. Register")
            print("3. Exit")
            print("="*80)
        else:
            user = self.library._current_user
            print("\n" + "="*80)
            print(f"🏛️  LIBRARY SYSTEM - Welcome, {user.name} ({user.role.value})")
            print("="*80)
            print("📚 Book Operations:")
            print("   4. View all books")
            print("   5. Search books")
            print("   6. Borrow book")
            print("   7. Return book")
            print("   8. View my borrowed books")
            
            if user.role in [UserRole.LIBRARIAN, UserRole.ADMIN]:
                print("\n👔 Librarian Operations:")
                print("   9. Add new book")
            
            print("\n👤 User Operations:")
            print("   10. View my profile")
            print("   11. View transaction history")
            print("   12. Pay fines")
            print("   13. Logout")
            print("   14. Save & Exit")
            print("="*80)
    
    def run(self):
        # Create default admin if no users exist
        if not self.library._users:
            self.library._users['admin'] = User(
                'admin', 'Administrator', 'admin@library.com', '000-000-0000',
                'admin123', UserRole.ADMIN
            )
            print("ℹ️  Default admin created: ID='admin', Password='admin123'")
        
        while True:
            try:
                self.display_menu()
                choice = input("\n👉 Enter your choice: ").strip()
                
                if choice == '1':
                    self.login()
                elif choice == '2':
                    self.register()
                elif choice == '3':
                    self.exit_system()
                    break
                elif choice == '4':
                    self.library.display_all_books()
                elif choice == '5':
                    self.search_books()
                elif choice == '6':
                    self.borrow_book()
                elif choice == '7':
                    self.return_book()
                elif choice == '8':
                    self.library.view_borrowed_books()
                elif choice == '9':
                    self.add_book()
                elif choice == '10':
                    self.view_profile()
                elif choice == '11':
                    self.library.view_transaction_history()
                elif choice == '12':
                    self.pay_fines()
                elif choice == '13':
                    self.library.logout()
                elif choice == '14':
                    self.library.save_data()
                    break
                else:
                    print("❌ Invalid choice! Please try again.")
                
                input("\n⏎ Press Enter to continue...")
                
            except LibraryException as e:
                print(f"❌ {str(e)}")
                input("\n⏎ Press Enter to continue...")
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ An error occurred: {str(e)}")
                input("\n⏎ Press Enter to continue...")
    
    def login(self):
        print("\n--- LOGIN ---")
        user_id = input("User ID: ").strip()
        password = input("Password: ").strip()
        self.library.login(user_id, password)
    
    def register(self):
        print("\n--- REGISTER NEW USER ---")
        user_id = input("User ID: ").strip()
        name = input("Full Name: ").strip()
        email = input("Email: ").strip()
        phone = input("Phone: ").strip()
        password = input("Password: ").strip()
        
        print("\nSelect Role:")
        print("1. Member (default)")
        print("2. Librarian")
        role_choice = input("Choice (1-2): ").strip()
        
        role = UserRole.MEMBER if role_choice == '1' else UserRole.LIBRARIAN
        
        if self.library.register_user(user_id, name, email, phone, password, role):
            print(f"✅ Registration successful! You can now login.")
    
    def search_books(self):
        print("\n--- SEARCH BOOKS ---")
        print("Search by:")
        print("1. Title")
        print("2. Author")
        print("3. ISBN")
        
        choice = input("Choice (1-3): ").strip()
        search_by = {'1': 'title', '2': 'author', '3': 'isbn'}.get(choice, 'title')
        
        query = input(f"Enter {search_by}: ").strip()
        results = self.library.search_books(query, search_by)
        
        if results:
            print(f"\n✅ Found {len(results)} book(s):")
            for book in results:
                print(f"  • {book.get_info()}")
        else:
            print("❌ No books found.")
    
    def borrow_book(self):
        print("\n--- BORROW BOOK ---")
        isbn = input("Enter ISBN: ").strip()
        self.library.borrow_book(isbn)
    
    def return_book(self):
        print("\n--- RETURN BOOK ---")
        self.library.view_borrowed_books()
        isbn = input("\nEnter ISBN to return: ").strip()
        self.library.return_book(isbn)
    
    def add_book(self):
        print("\n--- ADD NEW BOOK ---")
        print("Book Type:")
        print("1. Fiction")
        print("2. Non-Fiction")
        print("3. Reference")
        
        type_choice = input("Choice (1-3): ").strip()
        
        isbn = input("ISBN: ").strip()
        title = input("Title: ").strip()
        author = input("Author: ").strip()
        year = int(input("Publication Year: ").strip())
        copies = int(input("Number of Copies: ").strip())
        
        if type_choice == '1':
            genre = input("Genre: ").strip()
            book = FictionBook(isbn, title, author, year, genre, copies)
        elif type_choice == '2':
            subject = input("Subject: ").strip()
            book = NonFictionBook(isbn, title, author, year, subject, copies)
        else:
            ref_type = input("Reference Type: ").strip()
            book = ReferenceBook(isbn, title, author, year, ref_type, copies)
        
        self.library.add_book(book)
    
    def view_profile(self):
        if self.library._current_user:
            print("\n" + "="*80)
            print(self.library._current_user.get_info())
            print("="*80)
    
    def pay_fines(self):
        user = self.library._current_user
        print(f"\n--- PAY FINES ---")
        print(f"Total Outstanding Fines: ${user._total_fines:.2f}")
        
        if user._total_fines > 0:
            try:
                amount = float(input("Enter payment amount: $").strip())
                self.library.pay_fines(amount)
            except ValueError:
                print("❌ Invalid amount!")
    
    def exit_system(self):
        print("\nDo you want to save before exiting?")
        choice = input("(Y/N): ").strip().upper()
        if choice == 'Y':
            self.library.save_data()
        print("\n👋 Thank you for using the Library Management System!")


# ==================== MAIN ====================
if __name__ == "__main__":
    console = LibraryConsole()
    console.run()
