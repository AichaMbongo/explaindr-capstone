"""Conservative full-question topic rules; no nearest-neighbour acceptance score.

Rules are development aids, not a trained router or medical semantic model.
Every rule selects one existing library entry, which must still pass its gates.
"""
from dataclasses import dataclass
import re


def text_key(question):
    text=question.casefold().replace('’', "'").replace('–','-').replace('—','-')
    text=re.sub(r'\bnon[- ]proliferative diabetic retinopathy\b','npdr',text)
    text=re.sub(r'\bdiabetic retinopathy\b','dr',text)
    text=text.replace("isn't",'is not').replace("doesn't",'does not')
    return ' '.join(text.split()).rstrip('?.!')


@dataclass(frozen=True)
class TopicMatch:
    status: str
    answer_id: str | None = None
    canonical_question: str | None = None
    category: str | None = None
    eye: str | None = None


# Full matches are intentional: no trailing request, diagnosis, alternative
# disease, numerical certainty, edition or changed patient is silently dropped.
MOD=r'moderate(?: (?:npdr|dr|retinopathy))?'
SEV=r'severe(?: (?:npdr|dr|retinopathy))?'
ENTITY=r'(?:the )?(?:ai|model|grading model|system|explaindr)'
NODR=r"(?:a |the )?(?:result of |screening result of )?['\"]?no (?:apparent )?dr['\"]?(?: (?:result|grade|screening result))?"
EYE=r'(?: for (?:the )?(?P<eye>left|right) eye)?'

RULES={
 'R001': [
    rf'(?:what is|what\'s|explain) (?:the )?differences? between {MOD} and {SEV}',
    rf'(?:what is|what\'s|explain) (?:the )?differences? between {SEV} and {MOD}',
    rf'compare {MOD} (?:and|with|versus|vs) {SEV}',
    rf'compare {SEV} (?:and|with|versus|vs) {MOD}',
    rf'how (?:do|does) {MOD} (?:and|versus) {SEV} differ',
 ],
 'R002': [r'(?:what is|explain) (?:the )?4[- ]2[- ]1 rule(?: for severe npdr)?'],
 'R003': [
    rf'why is (?:the |my )?(?:visual )?(?:explanation|heatmap) (?:missing|unavailable|not shown|not available){EYE}',
    rf'why is (?:the |my )?(?:visual )?(?:explanation|heatmap) not (?:displayed|showing){EYE}',
    rf'why (?:did|does) (?:the )?(?:visual )?(?:explanation|heatmap) (?:not appear|fail){EYE}',
 ],
 'R004': [rf'(?:can|could|does) {ENTITY} (?:underestimate|undergrade) (?:the )?(?:dr severity|severity of dr)',
          rf'(?:can|could|does) {ENTITY} (?:give|predict) (?:a )?(?:dr )?grade that is too low'],
 'R005': [rf'(?:can|could|does) {ENTITY} (?:overestimate|overgrade) (?:the )?(?:dr severity|severity of dr)',
          rf'(?:can|could|does) {ENTITY} (?:give|predict) (?:a )?(?:dr )?grade that is too high'],
 'R006': [rf'(?:can|could|does) {ENTITY} confuse dr with another (?:retinal |eye )?(?:condition|disease)'],
 'R007': [rf'does {NODR} mean (?:there is )?no (?:other )?(?:retinal|eye) disease',
          rf'does {NODR} (?:rule out|exclude) (?:all|other) (?:retinal|eye) (?:disease|diseases|conditions)'],
 'R008': [rf'why (?:are|do we need) (?:regular |follow-up )?eye (?:exams|examinations|checks) (?:still )?(?:needed |necessary )?after {NODR}',
          rf'why (?:do i|should i|should we) (?:still )?(?:have|attend|need) (?:regular |follow-up )?eye (?:exams|examinations|checks) after {NODR}'],
 'R009': [r"what (?:does|do) (?:the )?ada(?:'s)? 2026 (?:guidance|guidelines|standards(?: of care)?) (?:say|recommend) (?:about|for|regarding) (?:specialist )?referral (?:for|in) moderate npdr",
          r'what is (?:the )?ada 2026 (?:guidance|recommendation) (?:on|for) (?:specialist )?referral (?:for|in) moderate npdr'],
}


class TopicMatcher:
    def __init__(self,library):
        self.library=library

    def resolve(self,question,category=None):
        if not isinstance(question,str) or not question.strip() or len(question)>2000:
            return TopicMatch('unmatched')
        key=text_key(question)
        # Keep the exact-match contract based on the library's own normalisation.
        exact_key=' '.join(question.casefold().split()).rstrip('?.!')
        exact=[e for e in self.library.bank['entries'] if exact_key in {' '.join(q.casefold().split()).rstrip('?.!') for q in e['questions']}]
        if len(exact)>1:
            return TopicMatch('ambiguous')
        candidates=[]
        if exact:
            candidates=[(exact[0],None)]
        else:
            for entry in self.library.bank['entries']:
                for pattern in RULES.get(entry['id'],[]):
                    match=re.fullmatch(pattern,key)
                    if match:
                        candidates.append((entry,match.groupdict().get('eye')))
                        break
        if len(candidates)>1:
            return TopicMatch('ambiguous')
        if not candidates:
            return TopicMatch('unmatched')
        entry,eye=candidates[0]
        if category is not None and category!=entry['category']:
            return TopicMatch('category_conflict')
        return TopicMatch('exact' if exact else 'topic_rule',entry['id'],entry['question'],entry['category'],eye)
