"""
重新生成 src/tiny_gui/ui/display/icons.py（Ant Design Outlined 图标库）。

数据源：npm 包 @ant-design/icons-svg v4.4.2 的 inline-svg/outlined/*.svg。

用法::

    # 自动下载 npm 包并生成（需要网络与 npm）
    python scripts/regenerate_icons.py

    # 使用本地已解压的包目录（--source 指向含 inline-svg/outlined 的目录）
    python scripts/regenerate_icons.py --source path/to/package

    # 仅校验当前 icons.py 是否与数据源一致（CI 使用，不一致则退出码 1）
    python scripts/regenerate_icons.py --check

参数::

    --output  输出文件路径（默认 src/tiny_gui/ui/display/icons.py）
    --source  @ant-design/icons-svg 解压目录（默认自动 npm pack 下载）
"""

import argparse
import pathlib
import shutil
import subprocess
import sys
import tempfile

# npm 包版本（与 icons.py 头部声明的生成版本保持一致）
ICONS_SVG_VERSION = "4.4.2"
ICONS_SVG_PACKAGE = f"@ant-design/icons-svg@{ICONS_SVG_VERSION}"

# 品牌图标：保留在 _ICON_SVGS（可用 create_icon() 创建），
# 但不生成工厂函数、不加入 __all__（避免商标图标成为公开 API）。
BRAND_ICON_NAMES = frozenset(
    {
        "Alibaba", "Alipay", "AlipayCircle", "Aliwangwang", "Aliyun", "Amazon", "Android",
        "AntCloud", "AntDesign", "Apple", "Baidu", "Behance", "BehanceSquare", "Bilibili",
        "Chrome", "CodeSandbox", "Codepen", "CodepenCircle", "Dingding", "Dingtalk",
        "Dribbble", "DribbbleSquare", "Dropbox", "Facebook", "Github", "Gitlab", "Google",
        "GooglePlus", "Html5", "Ie", "Instagram", "Linkedin", "Medium", "MediumWorkmark",
        "Qq", "Reddit", "Sketch", "Skype", "Slack", "SlackSquare", "Taobao", "TaobaoCircle",
        "Twitter", "Wechat", "WechatWork", "Weibo", "WeiboCircle", "WeiboSquare", "WhatsApp",
        "Windows", "Yahoo", "Youtube", "Yuque", "Zhihu",
    }
)

DEFAULT_OUTPUT = pathlib.Path(__file__).resolve().parent.parent / "src" / "tiny_gui" / "ui" / "display" / "icons.py"

HEADER = f'''"""
Ant Design Outlined 图标库
基于 @ant-design/icons-svg v{ICONS_SVG_VERSION} 自动生成
所有图标以标准 SVG 内容存储，通过 Icon(svg=...) 直接使用
"""

from typing import Dict

from ...core import Color
from ...theme import DesignTokens
from .icon import Icon

'''

CREATE_ICON = '''def create_icon(name: str, size: float = 16, color: Color = DesignTokens.colors.text_regular, **kwargs) -> Icon:
    """
    根据图标名称创建 Icon 组件实例

    Args:
        name: 图标名称（kebab-case），如 "home", "search", "user"
        size: 图标大小，默认 16
        color: 图标颜色，默认为主题文字颜色
        **kwargs: 其他 Icon 组件参数

    Returns:
        Icon 组件实例

    Raises:
        ValueError: 图标名称不存在
    """
    if name not in _ICON_SVGS:
        raise ValueError(f"Unknown icon name: {name}. Available icons: {list(_ICON_SVGS.keys())}")
    return Icon(
        svg=_ICON_SVGS[name],
        size=size,
        color=color,
        **kwargs,
    )


'''


def transform_svg(svg: str) -> str:
    """将 npm 包中的 SVG 规范化为仓库存储格式（与原生成器行为一致）。"""
    svg = svg.strip()
    svg = svg.replace(' focusable="false"', "")
    svg = svg.replace(' fill-rule="evenodd"', "")
    svg = svg.replace(" />", "/>")
    svg = svg.replace("<defs><style/></defs>", "")
    svg = svg.replace('<g fill-opacity=".88">', "")
    svg = svg.replace("</g>", "")
    return svg


def kebab_to_pascal(kebab: str) -> str:
    return "".join(part.capitalize() for part in kebab.split("-"))


def collect_icons(source_dir: pathlib.Path) -> dict:
    """从 inline-svg/outlined/*.svg 读取图标，返回 {kebab_name: svg_str}（按名称排序）。"""
    outlined = source_dir / "inline-svg" / "outlined"
    if not outlined.is_dir():
        raise FileNotFoundError(f"{outlined} 不存在，请检查 --source 是否为 @ant-design/icons-svg 解压目录")
    icons = {}
    for f in sorted(outlined.glob("*.svg"), key=lambda p: p.stem):
        icons[f.stem] = transform_svg(f.read_text(encoding="utf-8"))
    return icons


def render(icons: dict) -> str:
    """按 icons.py 的固定格式渲染完整文件内容。"""
    out = [HEADER]
    out.append("_ICON_SVGS: Dict[str, str] = {\n")
    for name, svg in icons.items():
        out.append(f'    "{name}": \'{svg}\',\n')
    out.append("}\n\n\n")

    out.append(CREATE_ICON)

    exported = []
    for kebab, svg in icons.items():
        pascal = kebab_to_pascal(kebab)
        if pascal in BRAND_ICON_NAMES:
            continue
        exported.append((pascal, kebab))
        out.append(f"def {pascal}(size: float = 16, color: Color = DesignTokens.colors.text_regular, **kwargs) -> Icon:\n")
        out.append(f'    """Ant Design Outlined 图标: {kebab}"""\n')
        out.append(f'    return create_icon("{kebab}", size=size, color=color, **kwargs)\n\n\n')

    out.append("__all__ = [\n")
    for pascal, _kebab in exported:
        out.append(f'    "{pascal}",\n')
    out.append("]\n")
    return "".join(out)


def fetch_source() -> pathlib.Path:
    """通过 npm pack 下载并解压 @ant-design/icons-svg，返回解压后的 package 目录。"""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="icons-svg-"))
    (tmp / "package.json").write_text('{"name":"icons-gen","version":"1.0.0","private":true}', encoding="utf-8")
    subprocess.run(["npm", "pack", ICONS_SVG_PACKAGE], cwd=str(tmp), check=True, capture_output=True)
    tgz = next(tmp.glob("*.tgz"))
    subprocess.run(["tar", "-xzf", str(tgz)], cwd=str(tmp), check=True)
    return tmp / "package"


def main():
    parser = argparse.ArgumentParser(description="重新生成 icons.py（Ant Design Outlined 图标库）")
    parser.add_argument("--output", type=pathlib.Path, default=DEFAULT_OUTPUT, help="输出文件路径")
    parser.add_argument("--source", type=pathlib.Path, default=None, help="@ant-design/icons-svg 解压目录（默认自动下载）")
    parser.add_argument("--check", action="store_true", help="仅校验：生成的输出与目标文件不一致时退出码 1")
    args = parser.parse_args()

    source = args.source or fetch_source()
    icons = collect_icons(source)
    generated = render(icons)

    if args.check:
        target = args.output.read_text(encoding="utf-8")
        if generated != target:
            print(f"icons.py 与 @ant-design/icons-svg@{ICONS_SVG_VERSION} 不一致，请运行 scripts/regenerate_icons.py 重新生成")
            sys.exit(1)
        print(f"OK: {args.output} 与数据源一致（{len(icons)} 个图标）")
        return

    args.output.write_text(generated, encoding="utf-8")
    print(f"已生成 {args.output}（{len(icons)} 个图标，{len([n for n in icons if kebab_to_pascal(n) not in BRAND_ICON_NAMES])} 个公开工厂函数）")


if __name__ == "__main__":
    main()
