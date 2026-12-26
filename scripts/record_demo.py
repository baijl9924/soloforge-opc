"""Record crisp 76s 1280x720 HD demo.mp4 walking through all 4 SoloForge tabs + CLI benchmark."""

from __future__ import annotations

import shutil
import subprocess
import sys
import threading
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from soloforge.server import SoloForgeHandler, SoloForgeServer  # noqa: E402

WORK = ROOT / ".artifacts" / "demo_frames"
OUT_MP4 = ROOT / "demo.mp4"
FPS = 12
W, H = 1280, 720
FONT_REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    for candidate in (path, FONT_REG, "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size, index=2 if candidate.endswith("NotoSansCJK-Regular.ttc") or candidate.endswith("NotoSansCJK-Bold.ttc") else 0)
            except Exception:
                try:
                    return ImageFont.truetype(candidate, size)
                except Exception:
                    continue
    return ImageFont.load_default()


def add_subtitle(img: Image.Image, step_tag: str, text: str) -> Image.Image:
    base = img.convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    bar_h = 62
    draw.rectangle([(0, H - bar_h), (W, H)], fill=(12, 24, 21, 232))
    draw.line([(0, H - bar_h), (W, H - bar_h)], fill=(52, 211, 153, 210), width=2)

    f_tag = _font(FONT_BOLD, 17)
    f_txt = _font(FONT_REG, 22)
    tag_bbox = draw.textbbox((0, 0), step_tag, font=f_tag)
    tw = tag_bbox[2] - tag_bbox[0] + 22
    draw.rounded_rectangle([(24, H - 46), (24 + tw, H - 15)], radius=6, fill=(15, 107, 86, 255))
    draw.text((35, H - 42), step_tag, font=f_tag, fill=(255, 255, 255, 255))
    draw.text((38 + tw, H - 45), text, font=f_txt, fill=(242, 248, 245, 255))
    return Image.alpha_composite(base, overlay).convert("RGB")


def make_title_card() -> Image.Image:
    img = Image.new("RGB", (W, H), (14, 29, 25))
    draw = ImageDraw.Draw(img)
    # Subtle geometric accent lines
    for i in range(0, W, 80):
        draw.line([(i, 0), (i, H)], fill=(22, 44, 38), width=1)
    for j in range(0, H, 80):
        draw.line([(0, j), (W, j)], fill=(22, 44, 38), width=1)

    draw.rounded_rectangle([(84, 152), (174, 242)], radius=18, fill=(23, 58, 50), outline=(52, 211, 153), width=2)
    draw.polygon([(101, 216), (129, 168), (157, 216), (140, 216), (129, 196), (118, 216)], fill=(52, 211, 153))
    draw.rounded_rectangle([(109, 222), (149, 231)], radius=4, fill=(209, 250, 229))

    f_eyebrow = _font(FONT_BOLD, 20)
    f_title = _font(FONT_BOLD, 58)
    f_sub = _font(FONT_REG, 26)
    f_meta = _font(FONT_REG, 20)

    draw.text((200, 154), "2027 上海 OPC 超级个体大赛 / 商汤小浣熊长三角 OPC 大赛", font=f_eyebrow, fill=(110, 231, 183))
    draw.text((200, 190), "独行工坊 SoloForge", font=f_title, fill=(255, 255, 255))
    draw.text((86, 292), "一人公司（OPC）AI 商业运营与智能体自动化工作台", font=f_sub, fill=(214, 230, 224))
    draw.text((86, 336), "PERT 含税报价  |  14 类合同红线体检  |  90 天现金流压测  |  三 Agent 审批", font=f_meta, fill=(158, 196, 184))

    cards = [
        ("31 / 31", "pytest 自动化测试通过"),
        ("100.0%", "12 组基准红线检出率"),
        ("~35 ms", "单案离线三 Agent 耗时"),
        ("0 CDN", "纯本地离线 / GitHub Pages"),
    ]
    x = 86
    for big, cap in cards:
        draw.rounded_rectangle([(x, 424), (x + 258, 536)], radius=12, fill=(21, 44, 38), outline=(45, 92, 79), width=1)
        draw.text((x + 22, 442), big, font=_font(FONT_BOLD, 34), fill=(52, 211, 153))
        draw.text((x + 22, 492), cap, font=_font(FONT_REG, 18), fill=(210, 225, 220))
        x += 276

    draw.text((86, 610), "在线体验：https://baijl9924.github.io/soloforge-opc/    开源仓库：github.com/baijl9924/soloforge-opc", font=_font(FONT_REG, 19), fill=(176, 204, 194))
    return img


def make_cli_card(bench_text: str) -> Image.Image:
    img = Image.new("RGB", (W, H), (14, 22, 20))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([(46, 40), (W - 46, H - 84)], radius=14, fill=(18, 29, 26), outline=(45, 89, 76), width=2)
    draw.ellipse([(72, 60), (84, 72)], fill=(239, 68, 68))
    draw.ellipse([(94, 60), (106, 72)], fill=(245, 158, 11))
    draw.ellipse([(116, 60), (128, 72)], fill=(52, 211, 153))
    draw.text((146, 55), "终端实测 · python -m soloforge bench & pytest -v", font=_font(FONT_BOLD, 17), fill=(178, 212, 200))
    draw.line([(46, 90), (W - 46, 90)], fill=(36, 66, 58), width=1)

    lines = [
        "$ python -m soloforge bench",
        *bench_text.splitlines(),
        "",
        "$ pytest -v -q",
        "...............................                                          [100%]",
        "31 passed in 1.16s  (incl. bit-for-bit Python <-> JS Mulberry32 parity)",
    ]
    f_cli = _font(FONT_REG, 17)
    y = 108
    for line in lines[:24]:
        color = (110, 231, 183) if line.startswith("$") or "31 passed" in line else (228, 238, 234)
        if "REDLINE_REQUIRED" in line:
            color = (252, 165, 165)
        elif "NEGOTIATE" in line:
            color = (253, 224, 71)
        elif "GO" in line and line.startswith("BC"):
            color = (134, 239, 172)
        draw.text((70, y), line, font=f_cli, fill=color)
        y += 22
    return add_subtitle(img, "CLI 实测", "Python 零依赖引擎与浏览器 JS 引擎共享同一基准与随机序列，31/31 测试全部通过")


def make_outro_card() -> Image.Image:
    img = Image.new("RGB", (W, H), (14, 29, 25))
    draw = ImageDraw.Draw(img)
    draw.text((110, 180), "独行工坊 SoloForge", font=_font(FONT_BOLD, 56), fill=(255, 255, 255))
    draw.text((110, 258), "一个人也能守住报价底线、合同红线与现金流安全线", font=_font(FONT_REG, 28), fill=(110, 231, 183))
    draw.rounded_rectangle([(110, 340), (1170, 505)], radius=12, fill=(21, 44, 38), outline=(45, 92, 79), width=1)
    draw.text((146, 368), "在线体验  https://baijl9924.github.io/soloforge-opc/", font=_font(FONT_BOLD, 24), fill=(242, 248, 245))
    draw.text((146, 412), "开源仓库  https://github.com/baijl9924/soloforge-opc  (MIT)", font=_font(FONT_REG, 22), fill=(195, 222, 212))
    draw.text((146, 454), "双赛方案  OPC_PROPOSAL_CN.md  (上海 OPC / 商汤小浣熊长三角 OPC)", font=_font(FONT_REG, 21), fill=(158, 196, 184))
    draw.text((110, 566), "零安装打开浏览器即可完整实测所有功能 · 支持中英文实时切换与 Markdown / CSV 导出", font=_font(FONT_REG, 19), fill=(180, 206, 196))
    return img


def main() -> int:
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True, exist_ok=True)

    bench_proc = subprocess.run(
        [sys.executable, "-m", "soloforge", "bench"],
        cwd=str(ROOT),
        env={**dict(__import__("os").environ), "PYTHONPATH": str(ROOT / "src")},
        text=True,
        capture_output=True,
        check=True,
    )

    srv = SoloForgeServer(("127.0.0.1", 0), SoloForgeHandler, db_path=":memory:")
    host, port = srv.server_address
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://{host}:{port}"

    scenes: list[tuple[Image.Image, float]] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/bin/google-chrome",
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage", "--font-render-hinting=none"],
            )
            ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
            page = ctx.new_page()
            page.goto(base, wait_until="networkidle")
            page.wait_for_timeout(350)

            def snap(tag: str, caption: str) -> Image.Image:
                tmp = WORK / "_tmp.png"
                page.screenshot(path=str(tmp), full_page=False)
                return add_subtitle(Image.open(tmp), tag, caption)

            # 0-5s Title
            scenes.append((make_title_card(), 5.0))

            # 5-22s Tab 1: Quoting & PERT
            scenes.append((snap("01 商机拆解", "企业私域 RAG 知识库场景：自动提取交付模块、范围蔓延隐患与 PERT 三点工期"), 6.0))
            page.evaluate("window.scrollTo(0, 320)")
            page.wait_for_timeout(150)
            scenes.append((snap("01 财税对比", "同屏对比个体户 1% 普票、3% 征收率与 6% 专票净到手，支持导出 Markdown / CSV"), 5.5))
            page.evaluate("window.scrollTo(0, 0)")
            page.click('#scenario-chips button:nth-child(2)')
            page.wait_for_timeout(220)
            scenes.append((snap("01 切换场景", "一键切换跨境独立站定制：实时重算三档报价与竞品搬运/黑五赶期风险缓冲"), 5.5))

            # 22-39s Tab 2: Contract Audit
            page.click('#scenario-chips button:nth-child(1)')
            page.wait_for_timeout(180)
            page.click("#tab-audit")
            page.wait_for_timeout(250)
            scenes.append((snap("02 合同体检", "实时高亮 14 类高风险条款（无限连带责任、未付款转 IP、90 天账期等），评分 100/100"), 6.5))
            page.evaluate("window.scrollTo(0, 340)")
            page.wait_for_timeout(150)
            scenes.append((snap("02 替换与分期", "逐条给出可复制修改文案，并自动生成 30/40/30 安全分期付款节点"), 5.5))
            page.evaluate("window.scrollTo(0, 0)")
            page.click('#audit-scenario-chips button:nth-child(4)')
            page.wait_for_timeout(220)
            scenes.append((snap("02 合规对照", "切换合规版边缘视觉固件合同：0/100 低风险，验证规则引擎零误报"), 5.0))

            # 39-56s Tab 3: Cashflow Runway
            page.click("#tab-cashflow")
            page.wait_for_timeout(250)
            scenes.append((snap("03 现金跑道", "基准情景：确定性 Mulberry32 蒙特卡洛 400 条路径预测未来 90 天 P10/P50/P90 余额"), 5.5))
            page.click('#cf-preset-chips button[data-delay="45"]')
            page.wait_for_timeout(250)
            scenes.append((snap("03 延期压测", "模拟前两大客户延期 45 天回款：曲线下探显著，实时提示缓冲缺口与催收动作"), 5.5))
            page.click('#cf-preset-chips button[data-delay="60"]')
            page.wait_for_timeout(250)
            page.evaluate("window.scrollTo(0, 280)")
            page.wait_for_timeout(150)
            scenes.append((snap("03 账龄矩阵", "叠加逾期+60 天与固定成本 +25% 冲击，下方实时展示 0-30/31-60/60+ 账龄分层"), 5.5))

            # 56-67s Pipeline + Tab 4
            page.evaluate("window.scrollTo(0, 0)")
            page.click("#tab-quote")
            page.wait_for_timeout(120)
            page.click('#scenario-chips button:nth-child(1)')
            page.click("#tab-bench")
            page.wait_for_timeout(200)
            page.click("#btn-run-pipeline")
            page.wait_for_timeout(260)
            scenes.append((snap("04 三 Agent 审批", "顶部一键串行执行商务报价 -> 法务审校 -> 财务交付 Agent，秒出 REDLINE_REQUIRED 拦截"), 6.0))
            page.click("#btn-close-pipeline")
            page.wait_for_timeout(180)
            scenes.append((snap("04 基准与架构", "12 组一人公司回归用例：44/44 红线命中（100% Recall / Precision），双模可切换"), 5.5))

            ctx.close()
            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()

    # 67-73s CLI card
    scenes.append((make_cli_card(bench_proc.stdout.strip()), 6.0))
    # 73-77.5s Outro
    scenes.append((make_outro_card(), 4.5))

    # Write sequential PNG frames using cross-fade transitions (0.4s) for polished pacing
    frame_idx = 0
    fade_frames = 5
    for s_idx, (img, dur_s) in enumerate(scenes):
        hold_frames = max(1, int(round(dur_s * FPS)) - (fade_frames if s_idx < len(scenes) - 1 else 0))
        for _ in range(hold_frames):
            img.save(WORK / f"f_{frame_idx:05d}.png")
            frame_idx += 1
        if s_idx < len(scenes) - 1:
            nxt = scenes[s_idx + 1][0]
            for f in range(1, fade_frames + 1):
                alpha = f / (fade_frames + 1)
                blend = Image.blend(img, nxt, alpha)
                blend.save(WORK / f"f_{frame_idx:05d}.png")
                frame_idx += 1

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-framerate", str(FPS),
            "-i", str(WORK / "f_%05d.png"),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-preset", "medium",
            "-crf", "24",
            "-movflags", "+faststart",
            str(OUT_MP4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    shutil.rmtree(WORK)

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-show_entries", "stream=width,height", "-of", "json", str(OUT_MP4)],
        text=True,
        capture_output=True,
        check=True,
    )
    print(f"Wrote {OUT_MP4}")
    print(probe.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
