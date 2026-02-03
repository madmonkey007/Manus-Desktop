import asyncio
import os
import time
from watchdog.observers.polling import PollingObserver as Observer # type: ignore
from watchdog.events import FileSystemEventHandler # type: ignore
from app.logger import logger

class FileStreamingHandler(FileSystemEventHandler):
    def __init__(self, queue, session_id, root_path, loop):
        self.queue = queue
        self.session_id = session_id
        self.root_path = root_path
        self.loop = loop
        self.last_positions = {}
        logger.info(f"Monitor Handler: Initialized for session {session_id}")

    def _push_event(self, event_data):
        """Thread-safe push to asyncio queue and log-based communication"""
        try:
            # 1. Traditional queue push (keep as fallback)
            self.loop.call_soon_threadsafe(self.queue.put_nowait, event_data)
            
            # 2. Log-based bus (highly reliable)
            import json
            logger.info(f"[FILE_EVENT_BUS] {json.dumps(event_data, ensure_ascii=False)}")
        except Exception as e:
            logger.error(f"Monitor: Error pushing event: {e}")

    def on_created(self, event):
        if event.is_directory: return
        rel_path = os.path.relpath(event.src_path, self.root_path)
        
        # RELAXED FILTERING: If we are monitoring this workspace, 
        # and the event is within it, we process it.
        logger.info(f"Monitor: STARTING stream for {rel_path}")
        self._push_event({
            "type": "file_operation_start",
            "data": {
                "path": rel_path,
                "action": "create",
                "language": self._guess_language(rel_path)
            }
        })
        self.last_positions[event.src_path] = 0

    def on_modified(self, event):
        if event.is_directory: return
        rel_path = os.path.relpath(event.src_path, self.root_path)
        
        if not self._is_text_file(rel_path): return
        self._read_and_push_chunk(event.src_path, rel_path)

    def _read_and_push_chunk(self, abs_path, rel_path):
        try:
            if not os.path.exists(abs_path): return
            current_size = os.path.getsize(abs_path)
            last_pos = self.last_positions.get(abs_path, 0)

            if current_size > last_pos:
                with open(abs_path, 'r', encoding='utf-8', errors='ignore') as f:
                    f.seek(last_pos)
                    chunk = f.read()
                if chunk:
                    logger.info(f"Monitor: Pushing {len(chunk)} chars for {rel_path}")
                    self._push_event({
                        "type": "file_content_chunk",
                        "data": {
                            "path": rel_path, "chunk": chunk,
                            "position": last_pos, "total": current_size
                        }
                    })
                    self.last_positions[abs_path] = current_size
        except Exception as e:
            logger.error(f"Monitor: Error reading {rel_path}: {e}")

    def on_closed(self, event):
        if event.is_directory: return
        rel_path = os.path.relpath(event.src_path, self.root_path)
        logger.info(f"Monitor: COMPLETED {rel_path}")
        self._read_and_push_chunk(event.src_path, rel_path)
        try:
            self._push_event({
                "type": "file_operation_complete",
                "data": {"path": rel_path, "size": os.path.getsize(event.src_path), "success": True}
            })
        except: pass

    def _guess_language(self, path):
        ext = os.path.splitext(path)[1].lower()
        mapping = {'.py': 'python', '.js': 'javascript', '.ts': 'typescript', '.html': 'html', '.css': 'css', '.json': 'json', '.md': 'markdown'}
        return mapping.get(ext, 'text')

    def _is_text_file(self, path):
        ext = os.path.splitext(path)[1].lower()
        return ext in ['.txt', '.md', '.py', '.js', '.ts', '.html', '.css', '.json', '.sh', '.yml', '.yaml']

class FileMonitor:
    def __init__(self, queue, session_id, root_path):
        self.queue = queue
        self.session_id = session_id
        # IMPORTANT: Workspace root is common, but events should be scoped
        self.root_path = root_path
        self.observer = Observer(timeout=0.1)
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = asyncio.get_event_loop()
        self.handler = FileStreamingHandler(queue, session_id, root_path, loop)

    def start(self):
        logger.info(f"🎥 Starting HIGH-FREQ monitor on {self.root_path}")
        try:
            self.observer.schedule(self.handler, self.root_path, recursive=True)
            self.observer.start()
        except Exception as e:
            logger.error(f"❌ Monitor failed: {e}")

    def stop(self):
        try:
            self.observer.stop()
            self.observer.join()
        except: pass
