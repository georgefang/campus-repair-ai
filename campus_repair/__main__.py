import logging
from campus_repair.config import Settings
from campus_repair.data.tickets import TicketRepository, initialize
from campus_repair.services.tickets import TicketService
from campus_repair.services.guide import GuideService
from campus_repair.services.model import IntentModel
from campus_repair.services.agent import RepairAgent
from campus_repair.api.auth import Sessions
from campus_repair.api.server import Server

def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        settings = Settings.from_env()
    except ValueError as exc:
        raise SystemExit(str(exc))
    initialize(settings.database)
    agent = RepairAgent(TicketService(TicketRepository(settings.database)), GuideService(), IntentModel(settings))
    server = Server(("127.0.0.1", settings.port), agent, Sessions(settings.passwords))
    print(f"校园报修助手：http://127.0.0.1:{settings.port}（Ctrl+C 停止）", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
