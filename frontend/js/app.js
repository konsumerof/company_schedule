const API_BASE_URL = 'http://127.0.0.1:8000';

// Общие функции для работы с API
class ScheduleAPI {
    static async getTimetable(tableName) {
        try {
            const response = await fetch(`${API_BASE_URL}/timetable?timetable=${encodeURIComponent(tableName)}`);
            if (!response.ok) {
                throw new Error(`Ошибка: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            throw new Error(`Не удалось получить расписание: ${error.message}`);
        }
    }

    static async editTimetable(timetable, username, days) {
    try {
        const response = await fetch(
            `${API_BASE_URL}/admin/edit?timetable=${encodeURIComponent(timetable)}&username=${encodeURIComponent(username)}&days=${encodeURIComponent(days)}`,
            { 
                method: 'GET',
                headers: {
                    'Accept': 'application/json',
                }
            }
        );
        
        const result = await response.json();
        
        // ВАЖНО: Проверяем статус в JSON ответе
        if (result.status === 'error') {
            throw new Error(result.message);
        }
        
        return result;
        
    } catch (error) {
        throw new Error(`Не удалось отредактировать расписание: ${error.message}`);
    }
}

    static async createTimetable(timetable, username = null, days = null) {
    try {
        let url = `${API_BASE_URL}/admin/create?timetable=${encodeURIComponent(timetable)}`;
        if (username && days) {
            url += `&username=${encodeURIComponent(username)}&days=${encodeURIComponent(days)}`;
        }
        
        const response = await fetch(url, { 
            method: 'GET',
            headers: {
                'Accept': 'application/json',
            }
        });
        
        const result = await response.json();
        
        // ВАЖНО: Проверяем статус в JSON ответе, а не HTTP статус
        if (result.status === 'error') {
            throw new Error(result.message);
        }
        
        return result;
        
    } catch (error) {
        throw new Error(`Не удалось создать расписание: ${error.message}`);
    }
}
}

// Функции для работы с таблицами
class TableRenderer {
    static renderTimetable(data, containerId) {
        const container = document.getElementById(containerId);
        if (!data.data || data.data.length === 0) {
            container.innerHTML = '<p>Расписание пустое</p>';
            return;
        }

        const table = document.createElement('table');
        table.className = 'data-table';

        // Создаем заголовок таблицы
        const thead = document.createElement('thead');
        const headerRow = document.createElement('tr');
        
        Object.keys(data.data[0]).forEach(key => {
            const th = document.createElement('th');
            th.textContent = this.formatHeader(key);
            headerRow.appendChild(th);
        });
        
        thead.appendChild(headerRow);
        table.appendChild(thead);

        // Создаем тело таблицы
        const tbody = document.createElement('tbody');
        data.data.forEach(row => {
            const tr = document.createElement('tr');
            Object.values(row).forEach(value => {
                const td = document.createElement('td');
                td.textContent = value;
                tr.appendChild(td);
            });
            tbody.appendChild(tr);
        });
        
        table.appendChild(tbody);
        container.innerHTML = '';
        container.appendChild(table);
    }

    static formatHeader(key) {
        const headers = {
            'id': 'ID',
            'username': 'Имя пользователя',
            'days': 'Дни',
            'created_at': 'Дата создания'
        };
        return headers[key] || key;
    }

    static showMessage(message, isError = false, containerId) {
        const container = document.getElementById(containerId);
        const messageDiv = document.createElement('div');
        messageDiv.className = `response-message ${isError ? 'response-error' : ''}`;
        messageDiv.textContent = message;
        container.innerHTML = '';
        container.appendChild(messageDiv);
    }
}
