import { api } from './api.js';

export const auth = {
    getToken: () => localStorage.getItem('token'),
    
    getUser: () => JSON.parse(localStorage.getItem('user') || 'null'),
    
    async login(email, password) {
        const data = await api.login(email, password);
        localStorage.setItem('token', data.access_token);
        const user = await api.getMe();
        localStorage.setItem('user', JSON.stringify(user));
        return user;
    },
    
    async register(data) {
        await api.register(data);
    },
    
    logout() {
        localStorage.clear();
        window.location.reload();
    }
};