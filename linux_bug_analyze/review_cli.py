"""One command to start/resume the local screening workbench (Web UI or headless CLI)."""
import argparse
from importlib.metadata import PackageNotFoundError, version
import json
from pathlib import Path

from .config import load_settings, ConfigurationError
from .fast_screen_cli import run_lock
from .review_workflow import ReviewWorkflow
from .review_web import ReviewApplication, make_server


def _run_headless_actions(args, workflow, output):
    if args.prepare:
        workflow.prepare()
        print(workflow.progress)
    if args.label:
        if not args.decision:
            raise ConfigurationError('--label 需要配合 --decision {related,unrelated,uncertain}')
        workflow.label(args.label, args.role, args.decision, args.note or '')
        print(f'已标注 {args.label} [{args.role}] -> {args.decision}')
    if args.freeze:
        workflow.freeze()
        print(f'已冻结模型并抽取阈值检查集：{len(workflow.store.get("validation", []))} 条')
    if args.preview is not None:
        preview = dict(workflow.threshold_preview(args.preview))
        preview.pop('hashes', None)
        print(json.dumps(preview, ensure_ascii=False, indent=2))
    if args.select is not None:
        workflow.select(args.select)
        sel = workflow.store.get('selection')
        print(f'已冻结阈值 {sel["threshold"]}，待送 LLM 短判断：{sel["count"]} 条')
    if args.screen:
        workflow.screen()
        print(f'LLM 短判断阶段结束：{json.dumps(workflow.summary()["llm"], ensure_ascii=False)}')
    if args.sample:
        workflow.sample()
        plan = workflow.store.get('audit')
        print(f'已生成分层盲审抽样：共 {len(plan["samples"])} 条，总体分布 {plan["populations"]}')
    if args.next_role:
        nxt = workflow.next_record(args.next_role)
        if nxt is None:
            print('null')
        else:
            mat = workflow.material(nxt, args.next_role)
            print(json.dumps(mat, ensure_ascii=False, indent=2))
    if args.show:
        mat = workflow.material(args.show, args.role)
        print(json.dumps(mat, ensure_ascii=False, indent=2))
    if args.status:
        print(json.dumps(workflow.summary(), ensure_ascii=False, indent=2))
    if args.export_only:
        workflow.require_ready()
        workflow.export()
        print(f'已导出：{output / "summary.md"}')


def main(argv=None):
    parser = argparse.ArgumentParser(description='启动人机协同 commit 筛选工作台（支持浏览器界面与无界面 CLI 模式）')
    parser.add_argument('--settings', type=Path, default=Path('settings.toml'))
    parser.add_argument('--port', type=int)
    parser.add_argument('--no-browser', '--headless', dest='no_browser', action='store_true',
                        help='不启动本地 HTTP/浏览器界面，执行命令行阶段操作后直接退出')
    parser.add_argument('--status', action='store_true', help='输出当前工作台进度与统计 JSON 后退出')
    parser.add_argument('--prepare', action='store_true', help='无界面执行阶段 1：扫描 Git 历史并建立正则候选集')
    parser.add_argument('--next', dest='next_role', choices=('train', 'validation', 'audit'),
                        help='无界面获取指定队列的下一条待审提交材料 JSON')
    parser.add_argument('--show', metavar='HASH', help='无界面查看指定 commit 的盲审材料 JSON')
    parser.add_argument('--label', metavar='HASH', help='无界面提交单条标注（需配合 --role 与 --decision）')
    parser.add_argument('--role', choices=('train', 'validation', 'audit'), default='train',
                        help='无界面查看或标注使用的阶段队列（默认 train）')
    parser.add_argument('--decision', choices=('related', 'unrelated', 'uncertain'),
                        help='无界面标注结论')
    parser.add_argument('--note', default='', help='无界面标注备注/依据')
    parser.add_argument('--freeze', action='store_true', help='无界面执行阶段 2a：冻结 ASReview 模型并抽取阈值检查集')
    parser.add_argument('--preview', type=float, metavar='THRESHOLD', help='无界面预览指定阈值下的候选规模与检查集分布')
    parser.add_argument('--select', type=float, metavar='THRESHOLD', help='无界面执行阶段 2b：确认阈值并生成 LLM 待筛清单')
    parser.add_argument('--screen', action='store_true', help='无界面执行阶段 3：运行受预算保护的 LLM 批量短判断')
    parser.add_argument('--sample', action='store_true', help='无界面执行阶段 4：生成分层盲审与边界抽查样本')
    parser.add_argument('--export-only', action='store_true', help='更新 CSV/Markdown 后退出；不启动服务或调用模型')
    args = parser.parse_args(argv)

    headless = any((
        args.no_browser, args.status, args.prepare, args.next_role, args.show,
        args.label, args.freeze, args.preview is not None, args.select is not None,
        args.screen, args.sample, args.export_only,
    ))
    needs_asreview = not (args.export_only or args.status or args.show) or any((
        args.prepare, args.label, args.freeze, args.next_role == 'train',
    ))
    try:
        settings = load_settings(args.settings, required=True)
        if not headless or needs_asreview:
            try:
                installed = version('asreview')
            except PackageNotFoundError:
                raise ConfigurationError('缺少 ASReview。请先运行：python -m pip install -e ".[review]"') from None
            if installed != '3.0.8':
                raise ConfigurationError(f'ASReview 当前为 {installed}，本版本验证使用 3.0.8；请安装项目的 [review] 依赖。')
        port = args.port if args.port is not None else settings.review.port
        if not 1 <= port <= 65535:
            raise ConfigurationError('端口必须在 1–65535 内')
        output = settings.review.output_dir or settings.source.parent / 'review_workspace'
        with run_lock(output):
            workflow = ReviewWorkflow(settings, output)
            if headless:
                if args.no_browser and not any((
                    args.status, args.prepare, args.next_role, args.show, args.label,
                    args.freeze, args.preview is not None, args.select is not None,
                    args.screen, args.sample, args.export_only,
                )):
                    print(json.dumps(workflow.summary(), ensure_ascii=False, indent=2))
                else:
                    _run_headless_actions(args, workflow, output)
                return 0
            app = ReviewApplication(workflow)
            server = make_server(app, port)
            print(f'筛选工作台：http://127.0.0.1:{port}/#{app.token}', flush=True)
            print(f'远程服务器：先在本机运行 ssh -N -L {port}:127.0.0.1:{port} 用户@服务器，再打开上述链接。', flush=True)
            print('Ctrl+C 停止服务；标注自动保存。也可加 --no-browser / --status 等参数使用无界面 CLI 模式。', flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                print('正在停止派发并保存已发出请求的结果…', flush=True)
            finally:
                workflow.cancel.set()
                if workflow.runner:
                    workflow.runner.budget.stopped.set()
                app.reading.close()
                if app.thread:
                    app.thread.join()
                server.server_close()
        return 0
    except (ValueError, OSError) as exc:
        print(f'[错误] {exc}')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
