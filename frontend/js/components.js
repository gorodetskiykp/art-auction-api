export function getStatusName(status) {
    const names = {
        'draft': 'Черновик',
        'pending': 'На модерации',
        'active': 'Активен',
        'reserved': 'Резерв',
        'sold': 'Продано',
        'archived': 'Архив'
    };
    return names[status] || status;
}

export function getStatusColor(status) {
    const colors = {
        'draft': '#6c757d',
        'active': '#198754',
        'reserved': '#ffc107',
        'sold': '#0d6efd',
        'archived': '#343a40'
    };
    return colors[status] || '#ccc';
}

export function formatDate(dateString) {
    if (!dateString) return '';
    const date = new Date(dateString);
    return date.toLocaleString('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
}

export function formatPrice(value) {
    if (!value && value !== 0) return '0';
    // Форматируем число с разделителями тысяч (например: 1 000 000)
    return Number(value).toLocaleString('ru-RU');
}