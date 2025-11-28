import random
import tkinter as tk
from tkinter import ttk
from collections import defaultdict
from abc import ABC, abstractmethod


class Worker:
    def __init__(self, name):
        self.name = name
        self.busy_until = 0
        self.profit_generated = 0
        self.work_hours = 0
        self.daily_salary = 0
        self.weekly_salary = 0

    def assign_job(self, duration, current_time, profit):
        self.busy_until = current_time + duration
        self.profit_generated += profit
        self.work_hours += duration

    def calculate_salary(self, days_worked):
        min_salary = 1000 * days_worked
        calculated_salary = self.profit_generated * 0.35
        self.weekly_salary = max(min_salary, calculated_salary)
        self.daily_salary = self.weekly_salary / days_worked if days_worked > 0 else 0


class Workshop(ABC):
    def __init__(self, name, workers):
        self.name = name
        self.workers = workers
        self.queue = []
        self.completed_services = 0
        self.total_wait_time = 0
        self.max_queue_length = 0
        self.total_profit = 0

    def add_to_queue(self, car, duration, profit, arrival_time):
        self.queue.append((car, duration, profit, arrival_time))
        if len(self.queue) > self.max_queue_length:
            self.max_queue_length = len(self.queue)

    def process_queue(self, current_time):
        for worker in self.workers:
            if worker.busy_until <= current_time and self.queue:
                car, duration, profit, arrival_time = self.queue.pop(0)
                worker.assign_job(duration, current_time, profit)
                self.completed_services += 1
                self.total_wait_time += (current_time - arrival_time)
                self.total_profit += profit
                car.complete_service(self.name)
                return car
        return None

    def get_utilization(self, total_time):
        if total_time == 0 or not self.workers:
            return 0
        return sum(w.work_hours for w in self.workers) / (len(self.workers) * total_time) * 100


class InspectionWorkshop(Workshop):
    def __init__(self, workers):
        super().__init__("Техосмотр", workers)


class BodyRepairWorkshop(Workshop):
    def __init__(self, workers):
        super().__init__("Кузовной ремонт", workers)


class TireWorkshop(Workshop):
    def __init__(self, workers):
        super().__init__("Шиномонтаж", workers)


class EngineWorkshop(Workshop):
    def __init__(self, workers):
        super().__init__("Ремонт двигателя", workers)


class Car:
    def __init__(self, car_id):
        self.id = car_id
        self.workshops_needed = []
        self.completed_workshops = set()
        self.arrival_time = 0

    def add_workshop(self, workshop_type, duration, profit):
        self.workshops_needed.append((workshop_type, duration, profit))

    def complete_service(self, workshop_name):
        self.completed_workshops.add(workshop_name)

    def needs_more_services(self):
        return len(self.completed_workshops) < len(self.workshops_needed)


class AutoServiceApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Автосервис - Имитационная модель")
        self.setup_ui()

        self.workshops = {}
        self.cars = []
        self.current_time = 0
        self.day = 0
        self.total_profit = 0
        self.lost_cars = 0
        self.completed_cars = 0
        self.stats = defaultdict(list)
        self.simulation_running = False

    def setup_ui(self):
        params_frame = ttk.LabelFrame(self.root, text="Параметры", padding=10)
        params_frame.grid(row=0, column=0, padx=10, pady=5, sticky="nsew")

        ttk.Label(params_frame, text="Мастеров в цеху (2-7):").grid(row=0, column=0)
        self.k_entry = ttk.Spinbox(params_frame, from_=2, to=7)
        self.k_entry.grid(row=0, column=1)
        self.k_entry.set(3)

        ttk.Label(params_frame, text="Шаг моделирования (ч):").grid(row=1, column=0)
        self.m_entry = ttk.Spinbox(params_frame, from_=1, to=24)
        self.m_entry.grid(row=1, column=1)
        self.m_entry.set(1)

        ttk.Label(params_frame, text="Вариация времени (%):").grid(row=2, column=0)
        self.variation_entry = ttk.Spinbox(params_frame, from_=10, to=50)
        self.variation_entry.grid(row=2, column=1)
        self.variation_entry.set(20)

        self.start_btn = ttk.Button(params_frame, text="Начать моделирование", command=self.start_simulation)
        self.start_btn.grid(row=3, columnspan=2, pady=5)

        self.vis_frame = ttk.LabelFrame(self.root, text="Текущее состояние", padding=10)
        self.vis_frame.grid(row=0, column=1, rowspan=2, padx=10, pady=5, sticky="nsew")

        self.canvas = tk.Canvas(self.vis_frame, bg="white")
        self.canvas.pack(fill=tk.BOTH, expand=True)

        stats_frame = ttk.LabelFrame(self.root, text="Статистика", padding=10)
        stats_frame.grid(row=1, column=0, padx=10, pady=5, sticky="nsew")

        self.stats_text = tk.Text(stats_frame, height=15, width=60)
        scrollbar = ttk.Scrollbar(stats_frame, command=self.stats_text.yview)
        self.stats_text.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.stats_text.pack(fill=tk.BOTH, expand=True)

        self.root.columnconfigure(0, weight=1)
        self.root.columnconfigure(1, weight=2)
        self.root.rowconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

    def start_simulation(self):
        if self.simulation_running:
            return

        try:
            K = int(self.k_entry.get())
            M = int(self.m_entry.get())
            variation = int(self.variation_entry.get())

            if not (2 <= K <= 7):
                raise ValueError("Количество мастеров должно быть от 2 до 7")
            if not (1 <= M <= 24):
                raise ValueError("Шаг моделирования должен быть от 1 до 24 часов")
            if not (10 <= variation <= 50):
                raise ValueError("Вариация времени должна быть от 10% до 50%")

        except ValueError as e:
            self.stats_text.delete(1.0, tk.END)
            self.stats_text.insert(tk.END, f"Ошибка: {str(e)}\n")
            return

        self.setup_simulation(K, variation)
        self.simulation_running = True
        self.run_simulation(M)

    def setup_simulation(self, K, variation):
        self.workshops = {
            "inspection": InspectionWorkshop([Worker(f"Техосмотр-{i + 1}") for i in range(K)]),
            "body": BodyRepairWorkshop([Worker(f"Кузов-{i + 1}") for i in range(K)]),
            "tire": TireWorkshop([Worker(f"Шины-{i + 1}") for i in range(K)]),
            "engine": EngineWorkshop([Worker(f"Двигатель-{i + 1}") for i in range(K)])
        }

        self.work_params = {
            "inspection": {"duration": 2, "profit": 1500},
            "body": {"duration": 24, "profit": 10000},
            "tire": {"duration": 1, "profit": 2000},
            "engine": {"duration": 48, "profit": 25000}
        }

        self.current_time = 0
        self.day = 0
        self.cars = []
        self.total_profit = 0
        self.lost_cars = 0
        self.completed_cars = 0
        self.stats = defaultdict(list)
        self.stats_text.delete(1.0, tk.END)

    def run_simulation(self, M):
        working_hours = [12, 12, 12, 12, 12, 8, 8]

        for day in range(7):
            day_length = working_hours[day] * 60

            while self.current_time < day_length:
                self.simulation_step(M, day)
                self.current_time += M
                self.update_visualization()
                self.root.update()

            self.calculate_daily_stats(day)
            self.current_time = 0
            self.day += 1

        self.show_final_stats()
        self.simulation_running = False

    def simulation_step(self, M, day):
        time_factor = self.get_time_factor()
        if random.random() < 0.2 * time_factor:
            car = Car(len(self.cars) + 1)
            car.arrival_time = self.current_time + day * 24 * 60

            num_workshops = random.randint(1, min(3, len(self.work_params)))
            selected_workshops = random.sample(list(self.work_params.items()), num_workshops)

            for workshop_type, params in selected_workshops:
                duration = self.get_varied_duration(params["duration"])
                car.add_workshop(workshop_type, duration, params["profit"])
                self.workshops[workshop_type].add_to_queue(
                    car, duration, params["profit"], car.arrival_time)

            self.cars.append(car)

        for workshop in self.workshops.values():
            workshop.process_queue(self.current_time + day * 24 * 60)

        self.update_cars_status()

    def get_varied_duration(self, base_duration):
        variation = int(self.variation_entry.get()) / 100
        return random.uniform(
            max(1, base_duration * (1 - variation)),
            base_duration * (1 + variation)
        )

    def get_time_factor(self):
        progress = self.current_time / (12 * 60)
        return 0.5 + 2 * (1 - abs(progress - 0.5))

    def update_cars_status(self):
        current_total_time = self.current_time + self.day * 24 * 60
        for car in self.cars[:]:
            if not car.needs_more_services():
                self.completed_cars += 1
                self.cars.remove(car)
            elif current_total_time - car.arrival_time >= 7 * 24 * 60:
                self.lost_cars += 1
                self.cars.remove(car)

    def calculate_daily_stats(self, day):
        daily_profit = 0
        daily_stats = {
            "day": day,
            "served": 0,
            "lost": self.lost_cars,
            "queues": {},
            "utilization": {},
            "salaries": [],
            "workshop_profits": {}
        }

        for name, workshop in self.workshops.items():
            daily_stats["served"] += workshop.completed_services
            daily_stats["queues"][name] = len(workshop.queue)
            daily_stats["utilization"][name] = workshop.get_utilization(12 * 60)
            daily_stats["workshop_profits"][name] = workshop.total_profit

            for worker in workshop.workers:
                worker.calculate_salary(7)
                daily_stats["salaries"].append(worker.daily_salary)
                daily_profit += worker.profit_generated - worker.weekly_salary / 7

        self.total_profit += daily_profit
        self.stats["daily"].append(daily_stats)

    def update_visualization(self):
        self.canvas.delete("all")

        x, y = 50, 50
        width, height = 150, 140

        for name, workshop in self.workshops.items():
            self.canvas.create_rectangle(x, y, x + width, y + height, fill="lightblue")
            self.canvas.create_text(x + width / 2, y + 20, text=workshop.name, font=('Arial', 10, 'bold'))

            for i, worker in enumerate(workshop.workers[:5]):
                color = "red" if worker.busy_until > (self.current_time + self.day * 24 * 60) else "green"
                self.canvas.create_oval(x + 20 + i * 25, y + 40, x + 40 + i * 25, y + 60, fill=color)

            queue_text = f"Очередь: {len(workshop.queue)}"
            if workshop.max_queue_length > 5:
                queue_text += f" (макс: {workshop.max_queue_length})"
            self.canvas.create_text(x + width / 2, y + 80, text=queue_text)

            utilization = workshop.get_utilization(12 * 60)
            color = "red" if utilization < 50 else "green"
            self.canvas.create_text(x + width / 2, y + 100,
                                    text=f"Загрузка: {utilization:.1f}%",
                                    fill=color)

            self.canvas.create_text(x + width / 2, y + 120,
                                    text=f"Прибыль: {workshop.total_profit} руб",
                                    font=('Arial', 8))

            x += width + 30
            if x > 600:
                x = 50
                y += height + 30

    def show_final_stats(self):
        self.stats_text.delete(1.0, tk.END)
        self.stats_text.insert(tk.END, "=== Итоги недели ===\n\n")

        total_services = sum(workshop.completed_services for workshop in self.workshops.values())
        avg_service_time = sum(workshop.total_wait_time for workshop in
                               self.workshops.values()) / total_services if total_services > 0 else 0

        total_workers = sum(len(w.workers) for w in self.workshops.values())
        avg_utilization = sum(w.get_utilization(7 * 12 * 60) for w in self.workshops.values()) / len(self.workshops)

        all_salaries = []
        for workshop in self.workshops.values():
            for worker in workshop.workers:
                worker.calculate_salary(7)
                all_salaries.append(worker.daily_salary)
        avg_salary = sum(all_salaries) / len(all_salaries) if all_salaries else 0


        total_profit = sum(workshop.total_profit for workshop in self.workshops.values())
        total_salaries = sum(s for s in all_salaries) * 7  # Умножаем на 7 дней
        net_profit = total_profit - total_salaries

        self.stats_text.insert(tk.END,
                               f"Обслужено автомобилей: {self.completed_cars}\n"
                               f"Всего оказано услуг: {total_services}\n"
                               f"Среднее время обслуживания: {avg_service_time:.1f} мин\n"
                               f"Потеряно автомобилей: {self.lost_cars}\n\n"
                               f"=== Рабочие ===\n"
                               f"- Средняя занятость: {avg_utilization:.1f}%\n"
                               f"- Средняя зарплата: {avg_salary:.2f} руб/день\n"
                               f"- Общие расходы на зарплаты: {total_salaries:.2f} руб\n\n"
                               f"=== Финансы ===\n"
                               f"- Общая выручка: {total_profit:.2f} руб\n"
                               f"- Чистая прибыль: {net_profit:.2f} руб\n\n"
                               )

        self.stats_text.insert(tk.END, "=== По цехам ===\n")
        for name, workshop in self.workshops.items():
            avg_queue = sum(d["queues"][name] for d in self.stats["daily"]) / 7
            avg_util = sum(d["utilization"][name] for d in self.stats["daily"]) / 7
            total_profit = workshop.total_profit
            avg_service_time_workshop = workshop.total_wait_time / workshop.completed_services if workshop.completed_services > 0 else 0

            self.stats_text.insert(tk.END,
                                   f"\n{workshop.name}:\n"
                                   f"- Оказано услуг: {workshop.completed_services}\n"
                                   f"- Среднее время обслуживания: {avg_service_time_workshop:.1f} мин\n"
                                   f"- Средняя очередь: {avg_queue:.1f}\n"
                                   f"- Макс. очередь: {workshop.max_queue_length}\n"
                                   f"- Загрузка: {avg_util:.1f}%\n"
                                   f"- Прибыль: {total_profit:.2f} руб\n"
                                   )

root = tk.Tk()
app = AutoServiceApp(root)
root.geometry("1000x800")
root.mainloop()