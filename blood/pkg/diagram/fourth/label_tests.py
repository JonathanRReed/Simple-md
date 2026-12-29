"""Regression checks for label truncation even when the next run looks similar."""
import labels


def check():
    source = 'quadrantChart\n"Campaign: B": [0.2, 0.3]'
    native = {'kind': 'quadrantChart', 'items': []}
    model = {'type': 'quadrantChart'}
    required = labels.declarations(source, model, native, [])
    assert 'campaignb' in required
    assert 'campaignb' not in labels.CaptionIndex(['Campaign', 'Bold'])
    assert 'campaignb' in labels.CaptionIndex(['Campaign:', 'B'])
    assert 'campaignb' in labels.CaptionIndex(['Campaign: B'])
    assert 'tcp' not in labels.CaptionIndex(['tcpdump'])
    assert labels.plain('H<sub>2</sub>O') in labels.CaptionIndex(['H','2','O'])
    assert labels.plain('JIT <ins>Tier1</ins>') in labels.CaptionIndex(['JIT Tier1'])
    assert labels.plain('JIT <ins>Tier1</ins>') not in labels.CaptionIndex(['JIT'])
    assert labels.plain('A **bold** _word_') in labels.CaptionIndex(['A bold', 'word'])


if __name__ == '__main__':
    check()
