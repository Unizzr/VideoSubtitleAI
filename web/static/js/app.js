class VideoSubtitleApp {
    constructor() {
        this.taskId = null;
        this.ws = null;
        this.selectedFile = null;
        this.init();
    }

    init() {
        this.bindEvents();
        this.loadRecentTasks();
    }

    bindEvents() {
        const uploadArea = document.getElementById('uploadArea');
        const fileInput = document.getElementById('fileInput');
        const startButton = document.getElementById('startButton');
        const cancelButton = document.getElementById('cancelButton');
        const removeFile = document.getElementById('removeFile');
        const newTaskButton = document.getElementById('newTaskButton');

        uploadArea.addEventListener('click', () => fileInput.click());
        
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadArea.classList.add('upload-dragover');
        });

        uploadArea.addEventListener('dragleave', () => {
            uploadArea.classList.remove('upload-dragover');
        });

        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadArea.classList.remove('upload-dragover');
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                this.handleFileSelect(files[0]);
            }
        });

        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                this.handleFileSelect(e.target.files[0]);
            }
        });

        removeFile.addEventListener('click', () => this.clearFile());
        startButton.addEventListener('click', () => this.startProcessing());
        cancelButton.addEventListener('click', () => this.cancelTask());
        newTaskButton.addEventListener('click', () => this.reset());
    }

    handleFileSelect(file) {
        this.selectedFile = file;
        
        const fileName = document.getElementById('fileName');
        const fileSize = document.getElementById('fileSize');
        const fileInfo = document.getElementById('fileInfo');
        const uploadArea = document.getElementById('uploadArea');
        const startButton = document.getElementById('startButton');

        fileName.textContent = file.name;
        fileSize.textContent = this.formatFileSize(file.size);
        
        uploadArea.classList.add('hidden');
        fileInfo.classList.add('visible');
        startButton.disabled = false;

        this.showNotification('文件已选择: ' + file.name, 'success');
    }

    clearFile() {
        this.selectedFile = null;
        
        const fileName = document.getElementById('fileName');
        const fileSize = document.getElementById('fileSize');
        const fileInfo = document.getElementById('fileInfo');
        const uploadArea = document.getElementById('uploadArea');
        const startButton = document.getElementById('startButton');
        const fileInput = document.getElementById('fileInput');

        fileName.textContent = '';
        fileSize.textContent = '';
        
        uploadArea.classList.remove('hidden');
        fileInfo.classList.remove('visible');
        startButton.disabled = true;
        fileInput.value = '';
    }

    async startProcessing() {
        if (!this.selectedFile) {
            this.showNotification('请先选择文件', 'error');
            return;
        }

        const startButton = document.getElementById('startButton');
        startButton.disabled = true;
        startButton.classList.add('button-loading');
        startButton.textContent = '上传中...';

        try {
            const formData = new FormData();
            formData.append('file', this.selectedFile);

            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || '上传失败');
            }

            const data = await response.json();
            this.taskId = data.task_id;

            this.showProcessingUI();
            this.connectWebSocket();
            
            setTimeout(() => this.sendProcessRequest(), 500);

        } catch (error) {
            this.showNotification('错误: ' + error.message, 'error');
            startButton.disabled = false;
            startButton.classList.remove('button-loading');
            startButton.innerHTML = '<i class="ri-play-circle-line"></i>开始处理';
        }
    }

    showProcessingUI() {
        const progressSection = document.getElementById('progressSection');
        const resultSection = document.getElementById('resultSection');
        const fileInfo = document.getElementById('fileInfo');
        const uploadArea = document.getElementById('uploadArea');

        progressSection.classList.add('visible');
        resultSection.classList.remove('visible');
        fileInfo.classList.remove('visible');
        uploadArea.classList.add('hidden');

        this.resetProgressUI();
    }

    resetProgressUI() {
        const progressBar = document.getElementById('progressBar');
        const progressPercent = document.getElementById('progressPercent');
        const currentStage = document.getElementById('currentStage');
        const stageName = document.getElementById('stageName');
        const logContainer = document.getElementById('logContainer');

        progressBar.style.width = '0%';
        progressPercent.textContent = '0%';
        currentStage.textContent = '准备中...';
        stageName.textContent = '-';
        logContainer.innerHTML = '<p>等待任务开始...</p>';
    }

    connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/${this.taskId}`;
        
        this.ws = new WebSocket(wsUrl);

        this.ws.onopen = () => {
            console.log('WebSocket connected');
        };

        this.ws.onmessage = (event) => {
            try {
                const message = JSON.parse(event.data);
                this.handleWebSocketMessage(message);
            } catch (e) {
                console.error('Failed to parse WebSocket message:', e);
            }
        };

        this.ws.onclose = () => {
            console.log('WebSocket disconnected');
        };

        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
    }

    handleWebSocketMessage(message) {
        switch (message.type) {
            case 'task_progress':
                this.updateProgressUI(message.data);
                break;
            case 'task_status':
                this.handleStatusChange(message.data);
                break;
            case 'task_log':
                this.addLog(message.data);
                break;
        }
    }

    updateProgressUI(data) {
        const progress = data.progress;
        const progressBar = document.getElementById('progressBar');
        const progressPercent = document.getElementById('progressPercent');
        const currentStage = document.getElementById('currentStage');
        const stageName = document.getElementById('stageName');
        const elapsedTime = document.getElementById('elapsedTime');
        const taskStatus = document.getElementById('taskStatus');

        progressBar.style.width = `${progress.progress}%`;
        progressPercent.textContent = `${Math.round(progress.progress)}%`;
        currentStage.textContent = progress.message || progress.stage_name;
        stageName.textContent = progress.stage_name;
        elapsedTime.textContent = this.formatDuration(data.duration || 0);
        
        if (data.status === 'completed') {
            taskStatus.textContent = '已完成';
            taskStatus.className = 'value green';
        } else if (data.status === 'failed') {
            taskStatus.textContent = '失败';
            taskStatus.className = 'value red';
        } else if (data.status === 'cancelled') {
            taskStatus.textContent = '已取消';
            taskStatus.className = 'value yellow';
        } else {
            taskStatus.textContent = '处理中';
            taskStatus.className = 'value blue';
        }

        if (progress.logs && progress.logs.length > 0) {
            const logContainer = document.getElementById('logContainer');
            const lastLog = progress.logs[progress.logs.length - 1];
            const logLines = logContainer.querySelectorAll('p');
            let found = false;
            for (let line of logLines) {
                if (line.textContent === lastLog) {
                    found = true;
                    break;
                }
            }
            if (!found) {
                const p = document.createElement('p');
                p.textContent = lastLog;
                logContainer.appendChild(p);
                logContainer.scrollTop = logContainer.scrollHeight;
            }
        }
    }

    handleStatusChange(data) {
        if (data.status === 'completed') {
            setTimeout(() => this.loadTaskResult(), 500);
        } else if (data.status === 'failed') {
            this.showNotification('处理失败: ' + (data.error || '未知错误'), 'error');
        }
    }

    addLog(data) {
        const logContainer = document.getElementById('logContainer');
        const p = document.createElement('p');
        p.textContent = data.message;
        logContainer.appendChild(p);
        logContainer.scrollTop = logContainer.scrollHeight;
    }

    async sendProcessRequest() {
        const options = this.collectOptions();
        
        try {
            const response = await fetch(`/api/process/${this.taskId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(options)
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || '启动处理失败');
            }

            this.showNotification('处理已开始', 'info');
        } catch (error) {
            this.showNotification('错误: ' + error.message, 'error');
        }
    }

    collectOptions() {
        const modelSelect = document.getElementById('modelSelect');
        const languageSelect = document.getElementById('languageSelect');
        const bilingualCheckbox = document.getElementById('bilingualCheckbox');
        const embedCheckbox = document.getElementById('embedCheckbox');
        const styleSelect = document.getElementById('styleSelect');
        const fontSize = document.getElementById('fontSize');
        const fontColor = document.getElementById('fontColor');
        const outlineColor = document.getElementById('outlineColor');
        const outlineWidth = document.getElementById('outlineWidth');
        const positionSelect = document.getElementById('positionSelect');

        const formatCheckboxes = document.querySelectorAll('input[name="format"]:checked');
        const formats = Array.from(formatCheckboxes).map(cb => cb.value);

        return {
            model: modelSelect.value,
            language: languageSelect.value,
            formats: formats.length > 0 ? formats : ['srt'],
            bilingual: bilingualCheckbox.checked,
            embed_video: embedCheckbox.checked,
            style: styleSelect.value,
            font_size: parseInt(fontSize.value) || 48,
            font_color: fontColor.value,
            outline_color: outlineColor.value,
            outline_width: parseInt(outlineWidth.value) || 2,
            position: positionSelect.value,
            margin_v: 40,
            embed_quality: 'high',
            embed_gpu: false
        };
    }

    async loadTaskResult() {
        try {
            const response = await fetch(`/api/tasks/${this.taskId}`);
            if (!response.ok) {
                throw new Error('获取任务结果失败');
            }

            const task = await response.json();
            this.showResultUI(task);

        } catch (error) {
            console.error('Failed to load task result:', error);
        }
    }

    showResultUI(task) {
        const progressSection = document.getElementById('progressSection');
        const resultSection = document.getElementById('resultSection');
        const resultLanguage = document.getElementById('resultLanguage');
        const resultSegments = document.getElementById('resultSegments');
        const downloadList = document.getElementById('downloadList');
        const editButton = document.getElementById('editButton');

        progressSection.classList.remove('visible');
        resultSection.classList.add('visible');

        if (task.result) {
            resultLanguage.textContent = task.result.language_name || '未知';
            resultSegments.textContent = task.result.segment_count || 0;
        } else {
            resultLanguage.textContent = '-';
            resultSegments.textContent = '-';
        }

        downloadList.innerHTML = '';
        
        if (task.output_files) {
            const formatNames = {
                'srt': 'SRT 字幕',
                'ass': 'ASS 字幕',
                'vtt': 'VTT 字幕',
                'embedded': '带字幕视频',
                'embedded_video': '带字幕视频'
            };

            const formatIcons = {
                'srt': 'ri-file-text-line',
                'ass': 'ri-file-3-line',
                'vtt': 'ri-file-code-line',
                'embedded': 'ri-video-download-line',
                'embedded_video': 'ri-video-download-line'
            };

            for (const [format, path] of Object.entries(task.output_files)) {
                const item = document.createElement('a');
                item.href = `/api/download/${this.taskId}/${format}`;
                item.className = 'download-item';
                
                const formatName = formatNames[format] || format.toUpperCase();
                const iconClass = formatIcons[format] || 'ri-file-line';
                
                item.innerHTML = `
                    <div class="download-item-left">
                        <i class="${iconClass}"></i>
                        <div class="download-item-details">
                            <p class="name">${formatName}</p>
                            <p class="hint">${this.extractFilename(path)}</p>
                        </div>
                    </div>
                    <i class="ri-download-line download-icon"></i>
                `;
                
                downloadList.appendChild(item);
            }
        }

        if (Object.keys(task.output_files || {}).length > 0) {
            editButton.href = `/editor?task_id=${this.taskId}`;
            editButton.style.display = 'inline-flex';
        } else {
            editButton.style.display = 'none';
        }

        this.showNotification('处理完成！', 'success');
        this.loadRecentTasks();
    }

    extractFilename(path) {
        if (!path) return '';
        const parts = path.split(/[\\/]/);
        return parts[parts.length - 1];
    }

    async cancelTask() {
        if (!this.taskId) return;

        try {
            const response = await fetch(`/api/tasks/${this.taskId}/cancel`, {
                method: 'POST'
            });

            if (response.ok) {
                this.showNotification('取消请求已发送', 'info');
            }
        } catch (error) {
            this.showNotification('取消失败: ' + error.message, 'error');
        }
    }

    async loadRecentTasks() {
        try {
            const response = await fetch('/api/tasks');
            if (!response.ok) return;

            const data = await response.json();
            this.renderTaskList(data.tasks.slice(0, 5));
        } catch (error) {
            console.error('Failed to load tasks:', error);
        }
    }

    renderTaskList(tasks) {
        const taskList = document.getElementById('taskList');
        
        if (tasks.length === 0) {
            taskList.innerHTML = '<p class="empty">暂无任务记录</p>';
            return;
        }

        taskList.innerHTML = '';

        for (const task of tasks) {
            const item = document.createElement('div');
            item.className = 'task-item';
            
            let iconClass = '';
            if (task.status === 'completed') {
                iconClass = 'ri-checkbox-circle-line completed';
            } else if (task.status === 'failed') {
                iconClass = 'ri-close-circle-line failed';
            } else if (task.status === 'cancelled') {
                iconClass = 'ri-stop-circle-line cancelled';
            } else if (task.status === 'processing') {
                iconClass = 'ri-loader-4-line processing';
            } else {
                iconClass = 'ri-time-line pending';
            }
            
            const statusText = this.getStatusText(task.status);
            
            item.innerHTML = `
                <div class="task-item-left">
                    <i class="${iconClass}"></i>
                    <div class="task-item-details">
                        <p class="filename">${this.getTaskFilename(task)}</p>
                        <p class="meta">${statusText} · ${this.formatDuration(task.duration || 0)}</p>
                    </div>
                </div>
                <div class="task-item-actions">
                    ${task.status === 'completed' ? `
                        <button onclick="app.downloadAllTaskFiles('${task.task_id}')" class="task-action-btn" title="下载">
                            <i class="ri-download-line"></i>
                        </button>
                    ` : ''}
                </div>
            `;
            
            if (task.status === 'completed') {
                item.addEventListener('click', (e) => {
                    if (!e.target.closest('button')) {
                        window.location.href = `/editor?task_id=${task.task_id}`;
                    }
                });
            }
            
            taskList.appendChild(item);
        }
    }

    getTaskFilename(task) {
        if (task.metadata && task.metadata.original_filename) {
            return task.metadata.original_filename;
        }
        if (task.input_files && task.input_files.length > 0) {
            const path = task.input_files[0];
            const parts = path.split(/[\\/]/);
            return parts[parts.length - 1];
        }
        return task.task_id.substring(0, 8) + '...';
    }

    getStatusText(status) {
        const texts = {
            'pending': '等待中',
            'queued': '队列中',
            'processing': '处理中',
            'completed': '已完成',
            'failed': '失败',
            'cancelled': '已取消'
        };
        return texts[status] || status;
    }

    async downloadAllTaskFiles(taskId) {
        try {
            const response = await fetch(`/api/tasks/${taskId}`);
            if (!response.ok) return;

            const task = await response.json();
            
            if (task.output_files) {
                for (const format of Object.keys(task.output_files)) {
                    window.open(`/api/download/${taskId}/${format}`, '_blank');
                    await new Promise(resolve => setTimeout(resolve, 500));
                }
            }
        } catch (error) {
            this.showNotification('下载失败: ' + error.message, 'error');
        }
    }

    reset() {
        this.taskId = null;
        this.selectedFile = null;
        
        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }

        const progressSection = document.getElementById('progressSection');
        const resultSection = document.getElementById('resultSection');
        const fileInfo = document.getElementById('fileInfo');
        const uploadArea = document.getElementById('uploadArea');
        const startButton = document.getElementById('startButton');
        const fileInput = document.getElementById('fileInput');

        progressSection.classList.remove('visible');
        resultSection.classList.remove('visible');
        fileInfo.classList.remove('visible');
        uploadArea.classList.remove('hidden');
        startButton.disabled = true;
        startButton.classList.remove('button-loading');
        startButton.innerHTML = '<i class="ri-play-circle-line"></i>开始处理';
        fileInput.value = '';

        this.resetProgressUI();
    }

    formatFileSize(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    formatDuration(seconds) {
        if (seconds < 60) {
            return `${Math.round(seconds)}s`;
        } else if (seconds < 3600) {
            const mins = Math.floor(seconds / 60);
            const secs = Math.floor(seconds % 60);
            return `${mins}m ${secs}s`;
        } else {
            const hours = Math.floor(seconds / 3600);
            const mins = Math.floor((seconds % 3600) / 60);
            return `${hours}h ${mins}m`;
        }
    }

    showNotification(message, type = 'info') {
        const notification = document.getElementById('notification');
        const notificationIcon = document.getElementById('notificationIcon');
        const notificationText = document.getElementById('notificationText');
        const notificationContent = notification.querySelector('.notification-content');

        const icons = {
            'info': 'ri-information-line',
            'success': 'ri-checkbox-circle-line',
            'error': 'ri-error-warning-line',
            'warning': 'ri-alert-line'
        };

        const types = {
            'info': 'info',
            'success': 'success',
            'error': 'error',
            'warning': 'warning'
        };

        const iconColors = {
            'info': '#3b82f6',
            'success': '#22c55e',
            'error': '#ef4444',
            'warning': '#eab308'
        };

        notificationText.textContent = message;
        notificationIcon.className = icons[type];
        notificationIcon.style.color = iconColors[type];
        
        notificationContent.className = `notification-content ${types[type]}`;

        notification.classList.add('visible');

        setTimeout(() => {
            notification.classList.remove('visible');
        }, 3000);
    }
}

const app = new VideoSubtitleApp();
