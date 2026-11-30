import argparse
import json
import pwd
import signal
import sys

from .backend import check_backend
from .config import backend_endpoint, load_credential, valid_timeout, validate_polling_options
from .errors import DiagnosticError
from .polling import poll_associations, stop_polling


def add_backend_arguments(parser: argparse.ArgumentParser, *, polling: bool = False) -> None:
    parser.add_argument("--backend-url", required=True, help="Origem HTTPS do backend")
    parser.add_argument("--ca-file", help="Arquivo PEM de CA confiável para este processo; omitido usa a confiança padrão")
    parser.add_argument("--credential-file", required=True, help="Arquivo privado gerado pelo provisionamento")
    parser.add_argument("--timeout", type=float, default=10, help=(
        "Prazo total por consulta, até 120 segundos (padrão: 10)" if polling
        else "Timeout de operações de rede em segundos (padrão: 10)"
    ))
    parser.add_argument("--allow-local-http", action="store_true", help="Permite HTTP somente em loopback para desenvolvimento")


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lux-agent", description="Pareamento, polling e diagnóstico do Lux Agent.")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check-backend", help="Valida uma vez a comunicação autenticada", description="Valida uma vez a comunicação autenticada do Lux Agent.")
    add_backend_arguments(check)
    check.set_defaults(handler=run_check_backend)
    poll = commands.add_parser("poll", help="Consulta vínculos, envia relatórios e executa comandos", description="Consulta periodicamente os vínculos do próprio computador, sem alterá-los. Com --state-dir, executa comandos e, com relatório, o envia.")
    add_backend_arguments(poll, polling=True)
    poll.add_argument("--state-dir", help="Ativa comandos e relatórios com diário em diretório privado 0700")
    poll.add_argument("--managed-user", help="Conta infantil (não sudo) que recebe parental.app_filter.set")
    report = poll.add_mutually_exclusive_group()
    report.add_argument("--report-file", help="Arquivo JSON de relatório validado para envio autenticado")
    report.add_argument("--collect-report-file", help="Coleta aplicativos Linux e grava um relatório para envio")
    poll.add_argument("--interval", type=float, default=15, help="Intervalo base em segundos (padrão: 15)")
    poll.add_argument("--max-backoff", type=float, default=300, help="Teto do backoff com jitter (padrão: 300)")
    poll.add_argument("--jitter", type=float, default=0.2, help="Variação proporcional de 0 a menos de 1 (padrão: 0.2)")
    poll.add_argument("--max-queries", type=int, help="Limita tentativas, incluindo falhas; omitido mantém o ciclo")
    poll.set_defaults(handler=run_poll)
    parental = commands.add_parser("read-policies", help="Lê políticas locais sem alterá-las", description="Consulta políticas malcontent sem alterá-las ou pedir autorização interativa.")
    parental.add_argument("--user", required=True, help="Nome de login do usuário alvo")
    parental.set_defaults(handler=run_read_policies)
    prove = commands.add_parser("prove-app-filter", help="Prova escrita e releitura do filtro de aplicativos", description="Grava bloqueio de aplicativos e de instalação na conta gerenciada, relê e sempre restaura o filtro anterior.")
    prove.add_argument("--user", required=True, help="Nome de login da conta gerenciada")
    prove.add_argument("--block", action="append", required=True, metavar="SOURCE_ID", help="Aplicativo a bloquear, no formato desktop:<id>.desktop; repetível")
    prove.add_argument("--hold", type=float, default=0, help="Segundos com o bloqueio ativo antes de restaurar, até 600 (padrão: 0)")
    prove.set_defaults(handler=run_prove_app_filter)
    pair = commands.add_parser("pair", help="Pareia este computador com um responsável por QR", description="Pede a senha de administrador, mostra um QR para o app Piplup e reinicia o serviço após a confirmação.")
    pair.set_defaults(handler=run_pair)
    return parser


def run_check_backend(args: argparse.Namespace) -> int:
    try:
        if not valid_timeout(args.timeout):
            raise DiagnosticError("Timeout deve ser maior que zero e no máximo 120 segundos.", 2)
        endpoint = backend_endpoint(args.backend_url, args.allow_local_http)
        credential = load_credential(args.credential_file)
        count = check_backend(endpoint, credential, args.timeout, args.ca_file)
    except DiagnosticError as error:
        print(f"Erro: {error}", file=sys.stderr)
        return error.code
    print(f"Comunicação autenticada confirmada (HTTP 200); {count} associação(ões) no histórico. Isso não confirma aplicação de políticas.")
    return 0


def run_poll(args: argparse.Namespace) -> int:
    previous_handlers = {}
    journal = None
    try:
        validate_polling_options(args.interval, args.max_backoff, args.jitter, args.timeout, args.max_queries)
        endpoint = backend_endpoint(args.backend_url, args.allow_local_http)
        for signum in (signal.SIGINT, signal.SIGTERM):
            previous_handlers[signum] = signal.signal(signum, stop_polling)
        credential = load_credential(args.credential_file)
        report_file = args.report_file
        if args.collect_report_file is not None:
            from .collector import collect_report

            report_file = args.collect_report_file
            collect_report(report_file)
        processor = None
        if args.state_dir is not None:
            from .journal import CommandJournal
            from .commands import CommandProcessor

            origin = endpoint.removesuffix('/agent/associations')
            journal = CommandJournal(args.state_dir, origin, credential)
            processor = CommandProcessor(origin + '/agent/commands', credential, journal, args.timeout, args.ca_file,
                                         managed_user=args.managed_user)
        report_processor = None
        if report_file is not None:
            from .reports import ReportProcessor

            if journal is None:
                raise DiagnosticError('--report-file exige --state-dir.', 2)
            report_processor = ReportProcessor(origin + '/agent/reports', credential, journal, args.timeout, args.ca_file)
        return poll_associations(
            endpoint, credential, ca_file=args.ca_file, interval=args.interval, max_backoff=args.max_backoff,
            jitter=args.jitter, timeout=args.timeout, max_queries=args.max_queries, command_processor=processor,
            report_processor=report_processor, report_file=report_file,
        )
    except DiagnosticError as error:
        print(f"Erro: {error.category}: {error}", file=sys.stderr)
        return error.code
    except KeyboardInterrupt:
        print("Polling encerrado por sinal.", file=sys.stderr)
        return 0
    finally:
        if journal is not None:
            journal.close()
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)


def run_read_policies(args: argparse.Namespace) -> int:
    from .parental import query_policies

    try:
        user = pwd.getpwnam(args.user)
    except KeyError:
        print("Erro: usuário não encontrado.", file=sys.stderr)
        return 1
    try:
        result = query_policies(user)
    except DiagnosticError as error:
        print(f"Erro: {error}", file=sys.stderr)
        return error.code
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def run_prove_app_filter(args: argparse.Namespace) -> int:
    from .parental import prove_app_filter

    try:
        user = pwd.getpwnam(args.user)
    except KeyError:
        print("Erro: usuário não encontrado.", file=sys.stderr)
        return 1
    if not 0 <= args.hold <= 600:
        print("Erro: --hold deve estar entre 0 e 600 segundos.", file=sys.stderr)
        return 2
    try:
        result = prove_app_filter(user, args.block, args.hold)
    except DiagnosticError as error:
        print(f"Erro: {error}", file=sys.stderr)
        return error.code
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["matches"] and result["restored"] else 1


def run_pair(args: argparse.Namespace) -> int:
    from .pairing import run_pair as pair

    return pair()


def main(argv: list[str] | None = None) -> int:
    args = create_parser().parse_args(argv)
    return args.handler(args)


def check_backend_main(argv: list[str] | None = None) -> int:
    return main(["check-backend", *(sys.argv[1:] if argv is None else argv)])


def poll_main(argv: list[str] | None = None) -> int:
    return main(["poll", *(sys.argv[1:] if argv is None else argv)])


def read_policies_main(argv: list[str] | None = None) -> int:
    return main(["read-policies", *(sys.argv[1:] if argv is None else argv)])


def prove_app_filter_main(argv: list[str] | None = None) -> int:
    return main(["prove-app-filter", *(sys.argv[1:] if argv is None else argv)])
