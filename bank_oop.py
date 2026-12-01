from abc import ABC, abstractmethod


#Исключения

class InsufficientFundsError(Exception):
    """Недостаточно средств на счёте."""


#Маленькие интерфейсы (Interface Segregation)

class Logger(ABC):
    """Интерфейс журнала: только одна обязанность - записать сообщение."""

    @abstractmethod
    def log(self, message: str) -> None:
        ...


class InterestBearing(ABC):
    """Интерфейс для счетов, на которые начисляются проценты."""

    @abstractmethod
    def accrue_interest(self) -> float:
        ...


#Журнал (Single Responsibility)

class TransactionLog(Logger):
    """Отвечает ТОЛЬКО за хранение и вывод записей."""

    def __init__(self):
        self.__entries = []  # приватный список записей

    def log(self, message: str) -> None:
        self.__entries.append(message)

    def show(self) -> None:
        for i, entry in enumerate(self.__entries, 1):
            print(f"  {i}. {entry}")


#Базовый класс

class Account(ABC):
    """Абстрактный банковский счёт."""

    def __init__(self, owner: str, balance: float = 0.0):
        self.__owner = owner        # приватный атрибут
        self.__balance = 0.0        # приватный атрибут
        self.account_type = "Базовый"  # публичный атрибут
        if balance < 0:
            raise ValueError("Начальный баланс не может быть отрицательным")
        self.__balance = balance

    #Инкапсуляция: доступ через property
    @property
    def owner(self) -> str:
        return self.__owner

    @property
    def balance(self) -> float:
        return self.__balance

    # Защищённый метод: наследники меняют баланс только через него
    def _change_balance(self, delta: float) -> None:
        self.__balance += delta

    #Методы, общие для всех счетов
    def deposit(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Сумма пополнения должна быть положительной")
        self._change_balance(amount)

    def withdraw(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Сумма снятия должна быть положительной")
        if amount > self.available_funds():
            raise InsufficientFundsError(
                f"Недостаточно средств: доступно {self.available_funds():.2f}, нужно {amount:.2f}"
            )
        self._change_balance(-amount)

    #Полиморфные методы
    def available_funds(self) -> float:
        """Сколько можно снять. Наследники могут изменить."""
        return self.balance

    def month_end(self) -> float:
        """Действия в конце месяца. Возвращает изменение баланса."""
        return 0.0

    def describe(self) -> str:
        return f"[{self.account_type}] {self.owner}: {self.balance:.2f}"


#Наследники

class SavingsAccount(Account, InterestBearing):
    """Сберегательный счёт: начисляет проценты."""

    def __init__(self, owner: str, balance: float = 0.0, rate: float = 0.05):
        super().__init__(owner, balance)
        self.account_type = "Сберегательный"
        self.__rate = rate  # приватная годовая ставка

    @property
    def rate(self) -> float:
        return self.__rate

    def accrue_interest(self) -> float:
        interest = self.balance * self.__rate / 12
        self._change_balance(interest)
        return interest

    def month_end(self) -> float:  # полиморфизм
        return self.accrue_interest()

    def describe(self) -> str:  # полиморфизм
        return super().describe() + f" (ставка {self.__rate:.0%} годовых)"


class CheckingAccount(Account):
    """Расчётный счёт: есть овердрафт и ежемесячная комиссия."""

    def __init__(self, owner: str, balance: float = 0.0,
                 overdraft: float = 500.0, fee: float = 5.0):
        super().__init__(owner, balance)
        self.account_type = "Расчётный"
        self.__overdraft = overdraft
        self.__fee = fee

    def available_funds(self) -> float:  # полиморфизм: можно уйти в минус
        return self.balance + self.__overdraft

    def month_end(self) -> float:  # полиморфизм: списывается комиссия
        self._change_balance(-self.__fee)
        return -self.__fee

    def describe(self) -> str:  # полиморфизм
        return super().describe() + f" (овердрафт {self.__overdraft:.0f}, комиссия {self.__fee:.0f})"


#Банк (Dependency Inversion)

class Bank:
    """Работает с абстракциями Account и Logger, а не с конкретными классами."""

    def __init__(self, logger: Logger):
        self.__logger = logger
        self.__accounts = []

    def add_account(self, account: Account) -> None:
        self.__accounts.append(account)
        self.__logger.log(f"Открыт счёт: {account.describe()}")

    def transfer(self, source: Account, target: Account, amount: float) -> None:
        try:
            source.withdraw(amount)
            target.deposit(amount)
            self.__logger.log(f"Перевод {amount:.2f}: {source.owner} -> {target.owner}")
        except InsufficientFundsError as e:
            self.__logger.log(f"ОШИБКА перевода от {source.owner}: {e}")
            raise

    def close_month(self) -> None:
        for acc in self.__accounts:  # один код для любых типов счетов
            change = acc.month_end()
            self.__logger.log(f"Конец месяца, {acc.owner} ({acc.account_type}): {change:+.2f}")

    def report(self) -> None:
        for acc in self.__accounts:
            print(" ", acc.describe())


#Демонстрация

if __name__ == "__main__":
    log = TransactionLog()
    bank = Bank(log)

    anna = SavingsAccount("Анна", 1000, rate=0.06)
    boris = CheckingAccount("Борис", 200, overdraft=300, fee=5)
    bank.add_account(anna)
    bank.add_account(boris)

    print("== Начальное состояние ==")
    bank.report()

    print("\n== Инкапсуляция ==")
    print("Баланс Анны через property:", anna.balance)
    try:
        anna.balance = 1_000_000  # у property нет сеттера
    except AttributeError:
        print("Напрямую менять баланс нельзя (AttributeError)")
    print("Приватный атрибут снаружи недоступен:", hasattr(anna, "__balance"))

    print("\n== Полиморфизм: снятие 400 ==")
    for acc in (anna, boris):
        try:
            acc.withdraw(400)
            print(f"  {acc.owner}: снятие прошло, баланс {acc.balance:.2f}")
        except InsufficientFundsError as e:
            print(f"  {acc.owner}: {e}")

    print("\n== Перевод ==")
    bank.transfer(anna, boris, 100)

    print("\n== Ошибка перевода ==")
    try:
        bank.transfer(boris, anna, 5000)
    except InsufficientFundsError:
        print("  Перевод отклонён")

    print("\n== Конец месяца ==")
    bank.close_month()
    bank.report()

    print("\n== Журнал операций ==")
    log.show()

    print("\n== Liskov: любой наследник подставляется вместо Account ==")
    for acc in (anna, boris):
        assert isinstance(acc, Account)
        acc.deposit(10)
        print(" ", acc.describe())
