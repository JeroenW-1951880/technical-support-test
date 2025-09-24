from django.core.management.base import BaseCommand
from ...models import Vessel
from django.db import transaction
import threading


class Command(BaseCommand):
    help = "Simulate condition when withdrawing refrigerant from a vessel."

    def handle(self, *args, **kwargs):
        Vessel.objects.create(name="Test Vessel", content=50.0)
        self.stdout.write("Simulating condition...")
        self.run_simulation()

    def run_simulation(self):
        barrier = threading.Barrier(2)

        # Problem: race condition when two users try to withdraw refrigerant at the same time
        # Solution: use database transactions to ensure atomicity and consistency
        def user1():
            barrier.wait()
            with transaction.atomic(): # encapsulate in a transaction to mitigate race conditions
                vessel = Vessel.objects.select_for_update().get(id=1) # lock the row for this transaction: other transactions will wait
                self.stdout.write(f"User 1 sees content: {vessel.content} kg")
                if vessel.content < 10.0: # check if enough refrigerant is available, normally you don't want to work with magic numbers, but an amount variable
                    raise Exception("Not enough refrigerant in the vessel.")
                vessel.content -= 10.0
                vessel.save()

        def user2():
            barrier.wait()
            with transaction.atomic():
                vessel = Vessel.objects.select_for_update().get(id=1)
                self.stdout.write(f"User 2 sees content: {vessel.content} kg")
                if vessel.content < 10.0:
                    raise Exception("Not enough refrigerant in the vessel.")
                vessel.content -= 10.0
                vessel.save()

        # how I would implement the withrawel function:
        # param vessel_id: int - the id of the vessel to withdraw from
        # param amount: float - the amount of refrigerant to withdraw
        # raises Exception if not enough refrigerant is available
        def withdraw(vessel_id, amount):
            with transaction.atomic():
                vessel = Vessel.objects.select_for_update().get(id=vessel_id)
                if vessel.content < amount:
                    raise Exception("Not enough refrigerant in the vessel.")
                vessel.content -= amount
                vessel.save()

        t1 = threading.Thread(target=user1)
        t2 = threading.Thread(target=user2)
        try:
            t1.start()
            t2.start()
            t1.join()
            t2.join()
        except Exception as e: # catch any exception that might have occurred in the threads
            self.stdout.write(f"Exception occurred: {e}")

        vessel = Vessel.objects.get(id=1)
        self.stdout.write(f"Remaining content: {vessel.content} kg")
