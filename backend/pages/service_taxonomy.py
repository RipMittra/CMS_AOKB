"""Display taxonomy for imported service rows; source document headings stay intact."""


def category_group(item):
    if item.get('catalog_category') and item.get('catalog_group'):
        return item['catalog_category'], item['catalog_group']
    parts = [part.strip() for part in str(item.get('group', '')).split('/') if part.strip()]
    if not parts:
        return 'Медицинские услуги', 'Без группы'
    root = parts[0]
    group = parts[-1] if len(parts) > 1 else 'Без группы'
    if root == 'Медицинские услуги':
        if len(parts) > 2 and parts[1] == 'Клинико-диагностическая лаборатория':
            return 'Клинико-диагностическая лаборатория / Бактериологическая лаборатория', group
        if group == 'Бактериологическая лаборатория':
            return 'Клинико-диагностическая лаборатория / Бактериологическая лаборатория', group
        if 'койко-день' in group.casefold() or 'Немедицинские услуги' in group:
            return 'Немедицинские услуги', group
        return root, group
    if root == 'ОСП «Благовещенская центральная районная поликлиника»' and 'территориального центра медицины катастроф' in group.casefold():
        return 'Услуги территориального центра медицины катастроф', group
    if root == 'Областной перинатальный центр' and 'койко-день' in group.casefold():
        return 'Немедицинские услуги', group
    return root, group
