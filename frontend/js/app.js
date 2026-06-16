import { createApp } from 'https://unpkg.com/vue@3/dist/vue.esm-browser.js';
import { auth } from './auth.js';
import { api } from './api.js';
import { getStatusName, getStatusColor, formatDate, formatPrice } from './components.js';

createApp({
    data() {
        return {
            token: auth.getToken(),
            currentUser: auth.getUser() || {},
            loginForm: { email: '', password: '' },
            isRegistering: false,
            errorMessage: '',
            now: new Date(),
            timerInterval: null,
            artworks: [],
            loading: false,
            filterScope: 'all',
            filterStatus: 'all',
            filterType: 'all',
            sortBy: 'end_date',
            sortDirection: 'asc',
            bidHistories: {},
            loadingHistory: {},
            showHistory: {},
            filterArtist: '',
            artistSelectInstance: null,

            showCreateForm: false,
            newLot: {
                title: '',
                artist_name: '',
                start_price: '',
                buy_now_price: '',
                bid_increment: 100,
                auction_end: '',
                year_created: '',
                materials: '',
                dimensions: '',
                description: ''
            },

            showEditModal: false,
            editForm: {
                id: null,
                title: '',
                artist_name: '',
                start_price: 0,
                buy_now_price: null,
                bid_increment: 100,
                auction_end: '',
                year_created: '',
                materials: '',
                dimensions: '',
                description: ''
            },

            lastActionMsg: {}
        }
    },

    computed: {
        uniqueArtists() {
            const artists = this.artworks
                .map(art => art.artist_name)
                .filter(name => name && name.trim() !== ''); // Убираем пустые
            return [...new Set(artists)].sort(); // Убираем дубликаты и сортируем
        },
        filteredArtworks() {
            let result = [...this.artworks]; // Создаем копию массива

            // 1. Фильтр по владельцу
            if (this.filterScope === 'my') {
                result = result.filter(art => art.owner_id === this.currentUser.id);
            }

            // 2. Фильтр по статусу
            if (this.filterStatus !== 'all') {
                result = result.filter(art => art.status === this.filterStatus);
            }

            // 3. Фильтр по типу продажи (только с кнопкой "Купить сейчас")
            if (this.filterType === 'buy_now') {
                result = result.filter(art => art.buy_now_price && art.buy_now_price > 0);
            }

            // Фильтр по художнику
            if (this.filterArtist) {
                const search = this.filterArtist.toLowerCase();
                result = result.filter(art =>
                    art.artist_name && art.artist_name.toLowerCase().includes(search)
                );
            }

            // 4. Сортировка
            result.sort((a, b) => {
                let valA, valB;

                if (this.sortBy === 'price') {
                    valA = a.current_price;
                    valB = b.current_price;
                } else if (this.sortBy === 'end_date') {
                    // Если даты нет, отправляем в конец списка
                    valA = a.auction_end ? new Date(a.auction_end).getTime() : Infinity;
                    valB = b.auction_end ? new Date(b.auction_end).getTime() : Infinity;
                }

                return this.sortDirection === 'asc' ? valA - valB : valB - valA;
            });

            return result;
        }
    },

    async mounted() {
        this.startTimer();
        if (this.token) {
            try {
                this.currentUser = await api.getMe();
                localStorage.setItem('user', JSON.stringify(this.currentUser));
            } catch (e) { auth.logout(); }
            await this.fetchArtworks();
        }
        this.$nextTick(() => {
            this.artistSelectInstance = new TomSelect("#artist-filter", {
                create: false,
                sortField: { field: "text", direction: "asc" },
                placeholder: "Поиск автора...",
                maxOptions: null
            });
        });
    },
    beforeUnmount() {
        this.stopTimer();
    },
    methods: {
        getStatusName, getStatusColor, formatDate, formatPrice,
        async cancelAuction(id) {
            if (!confirm('Вы уверены? Аукцион будет остановлен, все ставки аннулированы.')) return;

            try {
                await api.archiveArtwork(id);
                this.fetchArtworks(); // Обновляем список после отмены
            } catch (e) {
                alert(e.message); // Покажем ошибку, если есть ставки (защита бэкенда)
            }
        },
        selectArtist(name) {
            this.filterArtist = name;
            
            // Принудительно обновляем виджет Tom Select
            if (this.artistSelectInstance) {
                this.artistSelectInstance.setValue(name);
            }

            this.filterScope = 'all'; 
            window.scrollTo({ top: 0, behavior: 'smooth' });
        },
        startTimer() {
            this.timerInterval = setInterval(() => {
                this.now = new Date();
            }, 1000);
        },

        stopTimer() {
            if (this.timerInterval) clearInterval(this.timerInterval);
        },

        getTimeRemaining(endTime) {
            if (!endTime) return '';
            const total = Date.parse(endTime) - Date.parse(this.now);

            if (total <= 0) return 'Завершено';

            const seconds = Math.floor((total / 1000) % 60);
            const minutes = Math.floor((total / 1000 / 60) % 60);
            const hours = Math.floor((total / (1000 * 60 * 60)) % 24);
            const days = Math.floor(total / (1000 * 60 * 60 * 24));

            let result = '';
            if (days > 0) result += `${days}д `;
            result += `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;

            return result;
        },
        async fetchArtworks() {
            this.loading = true;
            try {
                // 1. Загружаем публичные активные лоты
                const publicRes = await api.getArtworks().catch(() => []);

                // 2. Загружаем мои лоты (как художника)
                const myLotsRes = await api.getMyArtworks().catch(() => []);

                // 3. Загружаем мои выигрыши (как покупателя)
                const myWinsRes = await api.getMyWins().catch(() => []); // <-- Новый запрос

                // Объединяем все в один набор, убирая дубликаты по ID
                const allLots = [...publicRes, ...myLotsRes, ...myWinsRes];
                const uniqueMap = new Map();
                allLots.forEach(lot => uniqueMap.set(lot.id, lot));

                this.artworks = Array.from(uniqueMap.values());
            } catch (e) {
                console.error("Ошибка загрузки лотов", e);
            }
            this.loading = false;
        },
        async declineDeal(id) {
            if (!confirm('Отменить сделку? Лот вернется в черновики.')) return;
            try {
                await api.declineDeal(id);
                this.fetchArtworks();
            } catch (e) { alert(e.message); }
        },
        toggleMode() {
            this.isRegistering = !this.isRegistering;
            this.errorMessage = '';
        },

        async handleAuth() {
            this.errorMessage = '';
            try {
                if (this.isRegistering) {
                    if (!this.loginForm.email.includes('@')) throw new Error('Введите корректный email');
                    await auth.register(this.loginForm);
                    alert('Успешно! Войдите.');
                    this.isRegistering = false;
                } else {
                    await auth.login(this.loginForm.email, this.loginForm.password);
                    window.location.reload();
                }
            } catch (e) { this.errorMessage = e.message; }
        },

        logout() { auth.logout(); },

        cleanDates(data) {
            return {
                ...data,
                auction_start: data.auction_start || null,
                auction_end: data.auction_end || null
            };
        },

        async createArtwork() {
            if (!this.newLot.title || !this.newLot.start_price) {
                alert('Заполните название и стартовую цену');
                return;
            }

            try {
                const payload = this.cleanDates({
                    ...this.newLot,
                    start_price: Number(this.newLot.start_price),
                    buy_now_price: this.newLot.buy_now_price ? Number(this.newLot.buy_now_price) : null,
                    bid_increment: Number(this.newLot.bid_increment)
                });

                const lot = await api.createArtwork(payload);
                this.artworks.unshift(lot);
                this.showCreateForm = false;
                // Сброс формы
                this.newLot = { title: '', artist_name: '', year_created: '', materials: '', dimensions: '', start_price: '', buy_now_price: '', bid_increment: 100, auction_start: '', auction_end: '', description: '' };
            } catch (e) { alert(e.message); }
        },

        editLot(art) {
            // Копируем все поля из карточки в форму редактирования
            this.editForm = {
                id: art.id,
                title: art.title,
                artist_name: art.artist_name,

                // Новые атрибуты
                year_created: art.year_created || '',
                materials: art.materials || '',
                dimensions: art.dimensions || '',

                start_price: art.start_price,
                buy_now_price: art.buy_now_price,
                bid_increment: art.bid_increment,
                description: art.description,

                // Даты обрабатываем отдельно для формата input type="datetime-local"
                auction_end: art.auction_end ? art.auction_end.slice(0, 16) : ''
            };

            this.showEditModal = true;
        },

        async saveEdit() {
            try {
                const payload = this.cleanDates(this.editForm);
                const updated = await api.updateArtwork(this.editForm.id, payload);

                // Обновляем лот в локальном списке
                const index = this.artworks.findIndex(a => a.id === updated.id);
                if (index !== -1) this.artworks[index] = updated;

                this.showEditModal = false;
            } catch (e) { alert(e.message); }
        },

        async activateLot(id) {
            // Проверяем только дату окончания
            const lot = this.artworks.find(a => a.id === id);
            if (!lot || !lot.auction_end) {
                alert('Сначала укажите дату окончания аукциона в редактировании!');
                return;
            }

            if (!confirm('Запустить аукцион? После этого редактирование будет недоступно до завершения.')) return;

            try {
                await api.activateLot(id);
                this.fetchArtworks();
            } catch (e) { alert(e.message); }
        },
        async restoreLot(id) {
            if (!confirm('Лот вернется в черновики. Все ставки и даты будут сброшены. Продолжить?')) return;
            try {
                await api.restoreArtwork(id);
                this.fetchArtworks();
            } catch (e) { alert(e.message); }
        },
        async cancelAuction(id) {
            if (!confirm('Отменить аукцион? Лот вернется в черновики, все данные сбросятся.')) return;
            try {
                await api.cancelArtwork(id); // Используем новый метод
                this.fetchArtworks();
            } catch (e) { alert(e.message); }
        },
        async toggleHistory(artworkId) {
            // Переключаем видимость
            console.log(artworkId);
            console.log(this.showHistory[artworkId]);
            this.showHistory[artworkId] = !this.showHistory[artworkId];

            // Если блок открыли и данных еще нет — загружаем их
            if (this.showHistory[artworkId] && !this.bidHistories[artworkId]) {
                this.loadingHistory[artworkId] = true;
                try {
                    const history = await api.getBidHistory(artworkId);
                    this.bidHistories[artworkId] = history;
                } catch (e) {
                    console.error("Ошибка загрузки истории", e);
                    alert("Не удалось загрузить историю ставок");
                    this.showHistory[artworkId] = false; // Скрываем при ошибке
                } finally {
                    this.loadingHistory[artworkId] = false;
                }
            }
        },
        async finalizeSale(id) {
            try { await api.finalizeSale(id); this.fetchArtworks(); } catch (e) { alert(e.message); }
        },

        async quickBid(id) {
            try {
                await api.quickBid(id);
                this.lastActionMsg[id] = 'Ставка принята!';
                setTimeout(() => this.fetchArtworks(), 1000);
            } catch (e) { alert(e.message); }
        },
        async deleteLot(id) {
            if (!confirm('Вы уверены? Это действие нельзя отменить.')) return;
            try {
                await api.deleteArtwork(id);
                // Удаляем из локального списка без перезагрузки
                this.artworks = this.artworks.filter(a => a.id !== id);
            } catch (e) { alert(e.message); }
        },
        async buyNow(id) {
            if (!confirm('Купить лот?')) return;
            try { await api.buyNow(id); this.fetchArtworks(); } catch (e) { alert(e.message); }
        }
    }
}).mount('#app');