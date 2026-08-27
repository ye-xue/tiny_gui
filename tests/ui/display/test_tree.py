from tiny_gui.theme import theme_manager
from tiny_gui.ui import BoxConstraints, Tree
from tiny_gui.ui.display.tree import TreeNode


class TestTreeNode:
    def test_default(self):
        node = TreeNode(label="根节点")
        assert node.label == "根节点"
        assert node.key is not None
        assert node.children is None
        assert node.disabled is False
        assert node.expanded is False
        assert node.selected is False

    def test_with_children(self):
        child1 = TreeNode(label="子节点1")
        child2 = TreeNode(label="子节点2")
        parent = TreeNode(label="父节点", children=[child1, child2])
        assert len(parent.children) == 2

    def test_disabled(self):
        node = TreeNode(label="禁用", disabled=True)
        assert node.disabled is True

    def test_key(self):
        node = TreeNode(label="节点", key="custom-key")
        assert node.key == "custom-key"


class TestTree:
    def test_default(self):
        t = Tree()
        assert t.indent is None
        assert t.effective_indent == theme_manager.current_theme.tree_indent

    def test_with_nodes(self):
        nodes = [
            TreeNode(label="节点1", key="1"),
            TreeNode(label="节点2", key="2"),
        ]
        t = Tree(nodes=nodes)
        assert len(t._nodes) == 2

    def test_layout(self):
        nodes = [
            TreeNode(label="节点1", key="1"),
            TreeNode(label="节点2", key="2"),
        ]
        t = Tree(nodes=nodes)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_empty(self):
        t = Tree()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_flatten_visible(self):
        child = TreeNode(label="子节点", key="1-1")
        parent = TreeNode(label="父节点", key="1", children=[child])
        t = Tree(nodes=[parent])
        flat = t._flatten_visible_nodes(t._nodes, 0)
        assert len(flat) == 1  # collapsed, only parent visible
        parent.expanded = True
        flat = t._flatten_visible_nodes(t._nodes, 0)
        assert len(flat) == 2  # expanded, parent + child visible
