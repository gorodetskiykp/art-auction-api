const API_URL = 'http://localhost:8000/api/v1';

export async function fetchWithAuth(url, method = 'GET', body = null) {
    const token = localStorage.getItem('token');
    const headers = { 'Content-Type': 'application/json' };
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const config = { method, headers };
    if (body) config.body = JSON.stringify(body);

    try {
        const res = await fetch(`${API_URL}${url}`, config);
        
        // Если статус ошибки (4xx или 5xx)
        if (!res.ok) {
            let errorMessage = 'Ошибка сервера';
            try {
                const errData = await res.json();
                // Pydantic часто возвращает detail как строку или список
                errorMessage = errData.detail || JSON.stringify(errData);
                if (Array.isArray(errData.detail)) {
                    errorMessage = errData.detail[0].msg;
                }
            } catch (e) {
                // Если ответ не JSON (например, HTML ошибка Nginx/Uvicorn)
                errorMessage = await res.text(); 
            }
            throw new Error(errorMessage);
        }
        
        // Если ответ пустой (например, при DELETE 204 No Content)
        if (res.status === 204) return null;
        
        return res.json();
    } catch (error) {
        console.error("API Error:", error);
        throw error;
    }
}

// Специфичные методы API
export const api = {
    login: async (email, password) => {
        const params = new URLSearchParams();
        params.append('username', email);
        params.append('password', password);
        
        const res = await fetch(`${API_URL}/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: params
        });
        if (!res.ok) throw new Error('Неверный логин или пароль');
        return res.json();
    },
    
    register: (data) => fetchWithAuth('/register', 'POST', data),
    getMe: () => fetchWithAuth('/me'),
    getArtworks: () => fetchWithAuth('/artworks/'),
    getMyArtworks: () => fetchWithAuth('/artworks/my'),
    createArtwork: (data) => fetchWithAuth('/artworks/', 'POST', data),
    updateArtwork: (id, data) => fetchWithAuth(`/artworks/${id}`, 'PUT', data),
    submitArtwork: (id) => fetchWithAuth(`/artworks/${id}/submit`, 'POST'),
    finalizeSale: (id) => fetchWithAuth(`/artworks/${id}/finalize`, 'POST'),
    quickBid: (id) => fetchWithAuth(`/bids/artworks/${id}/quick`, 'POST'),
    buyNow: (id) => fetchWithAuth(`/artworks/${id}/buy-now`, 'POST'),
    deleteArtwork: (id) => fetchWithAuth(`/artworks/${id}`, 'DELETE'),
    activateLot: (id) => fetchWithAuth(`/artworks/${id}/activate`, 'POST'),
    archiveArtwork: (id) => fetchWithAuth(`/artworks/${id}/archive`, 'POST'),
    restoreArtwork: (id) => fetchWithAuth(`/artworks/${id}/restore`, 'POST'),
    cancelArtwork: (id) => fetchWithAuth(`/artworks/${id}/cancel`, 'POST'),
    getBidHistory: (id) => fetchWithAuth(`/bids/artworks/${id}/history`),
    getMyWins: () => fetchWithAuth('/artworks/my-wins'),
    declineDeal: (id) => fetchWithAuth(`/artworks/${id}/decline-deal`, 'POST')
};