from pathlib import Path
import difflib
root=Path(__file__).resolve().parent
repo=root.parents[1]
rel=Path('handoffs/PRINTER-RESEARCH-ENTRY-PROTOTYPE-20261128/prototype.py')
r=repo/'handoffs/INTENT-PRINT-R3-HANDOFF-20261202/isolated-shopping'/rel
p=root/'isolated-shopping'/rel
p.parent.mkdir(parents=True,exist_ok=True)
t=r.read_text(encoding='utf8')
t=t.replace('    def answer(self, text):', '''    def _conditions_changed(self, before):
        # Rotate the research token on actual research-input changes, not UI focus.
        if self.mode == 'handoff' and fingerprint(before) != fingerprint(confirmed_values(self.state)):
            self.research_id = uuid4().hex
            self._result = None
            self.notice = '研究条件已变化，旧结果失效。'

    def answer(self, text):''')
t=t.replace("        old_category=confirmed_values(self.state).get('category')","        before=deepcopy(confirmed_values(self.state))\n        old_category=before.get('category')")
t=t.replace("        if field=='category' and old_category","        self._conditions_changed(before)\n        if field=='category' and old_category")
t=t.replace("        self.state=submit_message(deepcopy(self.state),'category',text);self.focus=None","        before=deepcopy(confirmed_values(self.state))\n        self.state=submit_message(deepcopy(self.state),'category',text);self.focus=None\n        self._conditions_changed(before)")
t=t.replace('    def use_draft_goal(self):', '''    def change_condition(self, field, text):
        """Explicit correction via the real bridge, not direct field mutation."""
        self._sync()
        if self.mode == 'inactive' or field not in {'usage', *TOPICS}:
            raise ValueError('没有可更正的现行研究条件')
        before=deepcopy(confirmed_values(self.state))
        self.state=submit_message(deepcopy(self.state),field,text)
        self.focus=None
        self._conditions_changed(before)
        return self.view()

    def use_draft_goal(self):''')
assert t.count('self._conditions_changed(before)')==3
p.write_text(t,encoding='utf8',newline='\n')
original=(repo.parent/'shopping-decision-agent'/rel).read_text(encoding='utf8')
patch=''.join(difflib.unified_diff(original.splitlines(True),t.splitlines(True),fromfile='a/'+rel.as_posix(),tofile='b/'+rel.as_posix()))
(root/'shopping.patch').write_text(patch,encoding='utf8',newline='\n')
print(p)
