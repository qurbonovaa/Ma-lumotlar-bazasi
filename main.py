from sqlalchemy import (
    create_engine,
    ForeignKey,
    String,
    Integer,
    Table,
    Column,
    select,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    Session,
    selectinload,
)


# 1. Bazaviy klass
class Base(DeclarativeBase):
    pass


# 2. Many-to-Many bog‘lovchi jadval (Association Table)
reader_books = Table(
    "reader_books",
    Base.metadata,
    Column("reader_id", ForeignKey("readers.id"), primary_key=True),
    Column("book_id", ForeignKey("books.id"), primary_key=True),
)


# 3. Modellar
class Author(Base):
    __tablename__ = "authors"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))

    # One-to-Many: 1 muallif -> ko‘p kitob
    books: Mapped[list["Book"]] = relationship(
        back_populates="author", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"Author(id={self.id}, full_name='{self.full_name}')"


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(150))
    year: Mapped[int] = mapped_column(Integer)
    author_id: Mapped[int] = mapped_column(ForeignKey("authors.id"))

    author: Mapped["Author"] = relationship(back_populates="books")

    # Many-to-Many: ko‘p kitob <-> ko‘p o‘quvchi
    readers: Mapped[list["Reader"]] = relationship(
        secondary=reader_books, back_populates="books"
    )

    def __repr__(self) -> str:
        return f"Book(id={self.id}, title='{self.title}', year={self.year})"


class Reader(Base):
    __tablename__ = "readers"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(20))

    # Many-to-Many: ko‘p o‘quvchi <-> ko‘p kitob
    books: Mapped[list["Book"]] = relationship(
        secondary=reader_books, back_populates="readers"
    )

    def __repr__(self) -> str:
        return f"Reader(id={self.id}, full_name='{self.full_name}')"


# 4. Bazaga ulanish
engine = create_engine("sqlite:///library_m2m.db", echo=True)
Base.metadata.drop_all(engine)
Base.metadata.create_all(engine)


with Session(engine) as session:
    # ==========================================================
    # 1-SO‘ROV: QO‘SHISH (CREATE)
    # ==========================================================
    print("\n--- 1. CREATE: Muallif, kitob va o'quvchilarni qo'shish ---")
    author1 = Author(full_name="Abdulla Qodiriy")
    author2 = Author(full_name="O'tkir Hoshimov")

    book1 = Book(title="O'tkan kunlar", year=1926, author=author1)
    book2 = Book(title="Mehrobdan chayon", year=1929, author=author1)
    book3 = Book(title="Dunyoning ishlari", year=1982, author=author2)
    book4 = Book(title="Ikki eshik orasi", year=1986, author=author2)

    reader1 = Reader(full_name="Ali Valiyev", phone="+998901234567")
    reader2 = Reader(full_name="Madina Karimova", phone="+998937654321")

    # Many-to-Many bog‘lash: bitta kitobni ikkala o‘quvchi ham o‘qimoqda
    reader1.books.extend([book1, book3])
    reader2.books.extend([book1, book2])

    session.add_all([author1, author2, reader1, reader2])
    session.commit()

    # ==========================================================
    # 2-SO‘ROV: QIDIRISH (READ)
    # ==========================================================
    print("\n--- 2. READ: 1950-yildan keyingi kitoblarni qidirish ---")
    stmt = select(Book).where(Book.year > 1950).order_by(Book.year)
    for b in session.scalars(stmt).all():
        print(f"Topildi: {b.title} ({b.year})")

    # ==========================================================
    # 3-SO‘ROV: O‘ZGARTIRISH (UPDATE)
    # ==========================================================
    print("\n--- 3. UPDATE: O'quvchiga yangi kitob biriktirish ---")
    ali = session.scalars(
        select(Reader).where(Reader.full_name == "Ali Valiyev")
    ).one()
    mehrob = session.scalars(
        select(Book).where(Book.title == "Mehrobdan chayon")
    ).one()

    ali.books.append(mehrob)
    session.commit()
    print(f"Yangilandi: {ali.full_name} ro'yxatiga '{mehrob.title}' qo'shildi.")

    # ==========================================================
    # 4-SO‘ROV: O‘CHIRISH (DELETE)
    # ==========================================================
    print("\n--- 4. DELETE: Kitobni o'chirish ---")
    book_to_delete = session.scalars(
        select(Book).where(Book.title == "Ikki eshik orasi")
    ).one()
    session.delete(book_to_delete)
    session.commit()
    print(f"O'chirildi: '{book_to_delete.title}'")

    # ==========================================================
    # 5-SO‘ROV: ALOQALI MA’LUMOTNI CHIQARISH (N+1 muammosisiz)
    # ==========================================================
    print("\n--- 5. RELATIONSHIP: O'quvchilar va ularning kitoblari (selectinload) ---")
    stmt_rel = select(Reader).options(
        selectinload(Reader.books).selectinload(Book.author)
    )
    readers = session.scalars(stmt_rel).all()

    for reader in readers:
        print(f"\nO'quvchi: {reader.full_name} ({reader.phone})")
        for book in reader.books:
            print(f"  - {book.title} ({book.year}) | Muallif: {book.author.full_name}")
