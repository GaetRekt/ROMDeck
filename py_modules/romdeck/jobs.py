"""Bounded workers; durable state; cancellation cooperative and non-destructive."""
from .workers import DaemonExecutor
from .memory import release as release_memory
from threading import Event, RLock
import time
from typing import Callable
import json
from .database import Database
from .inhibit import TRANSFER_KINDS

PROGRESS_INTERVAL = 0.25
# Short tasks get their own worker (audit R-16, 18/11/2026): two 4 GB downloads used to
# hold both workers and leave a 512 KiB BIOS, a local import or a libretro core waiting.
SHORT_KINDS = frozenset({'system-asset-install','system-asset-import','libretro-core-install'})


class Jobs:
    def __init__(self, db: Database, workers=2, short_workers=1, inhibitor=None):
        self.db=db
        # Console debate, 12/12/2026 (point 3): a sleep and idle lock while a job moves data (inhibit.py).
        self.inhibitor=inhibitor
        self.db.mark_interrupted()
        try: self.db.prune_jobs()
        except Exception: pass
        # 22/12/2026: daemon workers (workers.py): a download still running never holds the backend's exit.
        self.pool=DaemonExecutor(max_workers=workers,thread_name_prefix='romdeck-job')
        self.short_pool=DaemonExecutor(max_workers=short_workers,thread_name_prefix='romdeck-job-short')
        self.cancel_events: dict[str, Event]={}
        self.lock=RLock()
        self.closed=False
        # Called as listener(kind, state) once a job ends (audit E-01: presence for DeckLink).
        self.listeners: list[Callable[[str,str],None]]=[]

    def submit(self, kind: str, worker: Callable, request=None):
        with self.lock:
            if self.closed: raise RuntimeError('Job manager closed')
            jid=self.db.create_job(kind,request)
            cancel=Event()
            self.cancel_events[jid]=cancel
            (self.short_pool if kind in SHORT_KINDS else self.pool).submit(self._run,jid,worker,cancel,kind)
            return jid

    def _run(self,jid,worker,cancel,kind=''):
        last={'at':0.0,'stage':None};final='failed'
        held=self.inhibitor is not None and kind in TRANSFER_KINDS
        if held:
            try: self.inhibitor.acquire()
            except Exception: held=False
        def progress(pct,stage,stage_pct,detail):
            # Workers report every 1-2 MiB block: a 4 GB game made 2 000 to 4 000 SQLite
            # commits. Write a stage change or 100 % at once, the rest at most every 250 ms
            # (audit B-08, 17/11/2026); the final state is written by _run itself.
            now=time.monotonic()
            if (stage==last['stage'] and float(pct)<100 and float(stage_pct)<100
                    and now-last['at']<PROGRESS_INTERVAL):
                return
            last['at']=now;last['stage']=stage
            self.db.job_update(jid,progress=max(0,min(100,float(pct))),stage=stage,
                stage_progress=max(0,min(100,float(stage_pct))),detail=str(detail)[:500])
        try:
            if cancel.is_set(): raise InterruptedError('Cancelled before start')
            self.db.job_update(jid,state='running',stage='starting')
            result=worker(cancel,progress)
            # Workers raise InterruptedError at safe cancellation points. Once a
            # worker returns its committed result, a late cancel cannot undo it.
            self.db.job_update(jid,state='complete',stage='complete',progress=100,
                   stage_progress=100,result_json=json.dumps(result,ensure_ascii=False))
            final='complete'
        except InterruptedError:
            if self.closed:
                # Lot 13 (19/11/2026): shutdown() cancels running workers to stop them. A
                # download stopped by a plugin reload or update showed « Opération annulée »
                # though the player cancelled nothing.
                final='interrupted'
                self.db.job_update(jid,state='interrupted',detail='Interrompue par un redémarrage')
            else:
                final='cancelled'
                self.db.job_update(jid,state='cancelled',stage='cancelled',detail='Annulée ; les fichiers temporaires conservés seront revérifiés à la reprise')
        except Exception as exc:
            self.db.job_update(jid,state='failed',stage='failed',error=f'{type(exc).__name__}: {exc}'[:400])
        finally:
            if held:
                try: self.inhibitor.release()
                except Exception: pass
            with self.lock: self.cancel_events.pop(jid,None)
            for listener in list(self.listeners):
                try: listener(kind,final)
                except Exception: pass
            # A scan, an import or an acquisition is the backend's biggest moment; give the
            # memory it used back to the system (memory.py, GameDeck rc633 lesson).
            release_memory()

    def cancel(self,jid: str):
        with self.lock:
            event=self.cancel_events.get(jid)
            if not event: return False
            event.set()
            return True

    def shutdown(self, timeout=None):
        """Refuse new jobs, signal cancellation, then wait at most ``timeout``.

        Returns the names of workers still running when the budget ends. Their
        staging and durable job rows are left untouched: the next start marks
        them interrupted and a retry validates the retained staging.
        """
        # 22/12/2026: a submit waiting on SQLite holds this lock; the unload does not wait for it.
        locked=self.lock.acquire(timeout=0.2 if timeout is not None else -1)
        try:
            self.closed=True
            for event in list(self.cancel_events.values()): event.set()
        finally:
            if locked: self.lock.release()
        pools=(self.pool,self.short_pool)
        if timeout is None:
            for pool in pools: pool.shutdown(wait=True, cancel_futures=True)
            return []
        for pool in pools: pool.shutdown(wait=False, cancel_futures=True)
        deadline=time.monotonic()+max(0.0,float(timeout))
        return [name for pool in pools for name in join_pool(pool,deadline)]


def join_pool(pool, deadline: float) -> list[str]:
    """Join an already shut down pool's threads until ``deadline`` (monotonic)."""
    threads=list(getattr(pool,'_threads',()) or ())
    for thread in threads:
        remaining=deadline-time.monotonic()
        if remaining<=0: break
        thread.join(remaining)
    return [thread.name for thread in threads if thread.is_alive()]
