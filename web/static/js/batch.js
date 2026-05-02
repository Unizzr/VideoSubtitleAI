class BatchProcessor {
    constructor() {
        this.taskId = null;
        this.selectedFiles = [];
        this.ws = null;
        
        this.init();
    }

    init() {
        this.bindEvents();
    }

    bindEvents() {
        const uploadArea = document.getElementById('batchUploadArea');
        const fileInput = document.getElementById('batchFileInput');
        const startButton = document.getElementById('batchStartButton');
        const cancelButton = document.getElementById('batchCancelButton');
        const clearFiles = document.getElementById('clearFiles');
        const newTaskButton = document.getElementById('batchNewTaskButton');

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
            const files = Array.from(e.dataTransfer.files);
            this.handleFilesSelect(files);
        });

        fileInput.addEventListener('change', (e) => {
            const files = Array.from(e.target.files);
            this.handleFilesSelect(files);
        });

        clearFiles.addEventListener('click', () => this.clearAllFiles());
        startButton.addEventListener('click', () => this.startBatchProcessing());
        cancelButton.addEventListener('click', () => this.cancelTask());
        newTaskButton.addEventListener('click', () => this.reset());
    }

    handleFilesSelect(files) {
        const validExtensions = [
            '.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.webm',
            '.mp3', '.wav', '.m4a', '.flac', '.aac', '.ogg'
        ];

        let added = 0;
        let skipped = 0;

        files.forEach(file => {
            const ext = '.' + file.name.split('.').pop().toLowerCase();
            
            if (!validExtensions.includes(ext)) {
                skipped++;
                return;
            }

            const exists = this.selectedFiles.some(f => f.name === file.name && f.size === file.size);
            if (!exists) {
                this.selectedFiles.push(file);
                added++;
            }
        });

        this.renderFileList();

        if (added > 0) {
            this.showNotification(`已添加 ${added} 个文件`, 'success');
        }
        if (skipped > 0) {
            this.showNotification(`跳过了 ${skipped} 个不支持的文件`, 'warning');
        }
    }

    renderFileList() {
        const fileListContainer = document.getElementById('fileListContainer');
        const fileCount = document.getElementById('fileCount');
        const batchFileList = document.getElementById('batchFileList');
        const startButton = document.getElementById('batchStartButton');

        fileCount.textContent = this.selectedFiles.length;

        if (this.selectedFiles.length === 0) {
            batchFileList.classList.add('hidden');
            startButton.disabled = true;
            fileListContainer.innerHTML = '<p class="text-gray-500 text-center py-4">暂无文件</p>';
            return;
        }

        batchFileList.classList.remove('hidden');
        startButton.disabled = false;

        fileListContainer.innerHTML = '';

        this.selectedFiles.forEach((file, index) => {
            const ext = '.' + file.name.split('.').pop().toLowerCase();
            const isVideo = ['.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.webm'].includes(ext);

            const item = document.createElement('div');
            item.className = 'flex items-center justify-between p-3 bg-gray-50 rounded-lg';
            item.dataset.index = index;

            item.innerHTML = `
                <div class="flex items-center">
                    <i class="${isVideo ? 'ri-video-line' : 'ri-music-2-line'} text-blue-600 text-xl mr-3"></i>
                    <div>
                        <p class="font-medium text-gray-900 text-sm">${file.name}</p>
                        <p class="text-xs text-gray-500">${this.formatFileSize(file.size)} · ${isVideo ? '视频' : '音频'}</p>
                    </div>
                </div>
                <button class="text-red-500 hover:text-red-700 p-1 remove-btn" data-index="${index}">
                    <i class="ri-close-circle-line text-lg"></i>
                </button>
            `;

            fileListContainer.appendChild(item);
        });

        fileListContainer.querySelectorAll('.remove-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const index = parseInt(e.currentTarget.dataset.index);
                this.removeFile(index);
            });
        });
    }

    removeFile(index) {
        this.selectedFiles.splice(index, 1);
        this.renderFileList();
    }

    clearAllFiles() {
        this.selectedFiles = [];
        this.renderFileList();
        this.showNotification('已清空文件列表', 'info');
    }

    async startBatchProcessing() {
        if (this.selectedFiles.length === 0) {
            this.showNotification('请先选择要处理的文件', 'warning');
            return;
        }

        const startButton = document.getElementById('batchStartButton');
        startButton.disabled = true;
        startButton.classList.add('button-loading');
        startButton.textContent = '上传中...';

        try {
            const formData = new FormData();
            this.selectedFiles.forEach(file => {
                formData.append('files', file);
            });

            const response = await fetch('/api/upload/batch', {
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
            startButton.innerHTML = '<i class="ri-play-circle-line mr-2"></i>开始批量处理';
        }
    }

    showProcessingUI() {
        const progressSection = document.getElementById('batchProgressSection');
        const resultSection = document.getElementById('batchResultSection');
        const batchFileList = document.getElementById('batchFileList');

        progressSection.classList.remove('hidden');
        resultSection.classList.add('hidden');
        batchFileList.classList.add('hidden');

        this.resetProgressUI();
    }

    resetProgressUI() {
        const progressBar = document.getElementById('batchProgressBar');
        const progressPercent = document.getElementById('batchProgressPercent');
        const processed = document.getElementById('batchProcessed');
        const elapsed = document.getElementById('batchElapsed');
        const currentFile = document.getElementById('currentProcessingFile');
        const logContainer = document.getElementById('batchLogContainer');

        progressBar.style.width = '0%';
        progressPercent.textContent = '0%';
        processed.textContent = `0 / ${this.selectedFiles.length}`;
        elapsed.textContent = '0s';
        currentFile.textContent = '等待中...';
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
        const progressBar = document.getElementById('batchProgressBar');
        const progressPercent = document.getElementById('batchProgressPercent');
        const processed = document.getElementById('batchProcessed');
        const elapsed = document.getElementById('batchElapsed');
        const currentFile = document.getElementById('currentProcessingFile');

        const currentProgress = (progress.processed_files / progress.total_files) * 100;
        progressBar.style.width = `${currentProgress}%`;
        progressPercent.textContent = `${Math.round(currentProgress)}%`;

        processed.textContent = `${progress.processed_files} / ${progress.total_files}`;
        elapsed.textContent = this.formatDuration(data.duration || 0);
        
        if (progress.current_file) {
            currentFile.textContent = progress.current_file;
        }

        if (progress.logs && progress.logs.length > 0) {
            const logContainer = document.getElementById('batchLogContainer');
            const lastLog = progress.logs[progress.logs.length - 1];
            const p = document.createElement('p');
            p.textContent = lastLog;
            p.className = 'log-entry';
            logContainer.appendChild(p);
            logContainer.scrollTop = logContainer.scrollHeight;
        }
    }

    handleStatusChange(data) {
        if (data.status === 'completed') {
            setTimeout(() => this.loadTaskResult(), 500);
        } else if (data.status === 'failed') {
            this.showNotification('处理失败: ' + (data.error || '未知错误'), 'error';
        }
    }

    addLog(data) {
        const logContainer = document.getElementById('batchLogContainer');
        const p = document.createElement('p');
        p.textContent = data.message;
        p.className = 'log-entry';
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

            this.showNotification('批量处理已开始', 'info');
        } catch (error) {
            this.showNotification('错误: ' + error.message, 'error');
        }
    }

    collectOptions() {
        const modelSelect = document.getElementById('batchModelSelect');
        const languageSelect = document.getElementById('batchLanguageSelect');
        const bilingualCheckbox = document.getElementById('batchBilingual');
        const styleSelect = document.getElementById('batchStyleSelect');
        const fontSize = document.getElementById('batchFontSize');
        const positionSelect = document.getElementById('batchPosition');

        const formatCheckboxes = document.querySelectorAll('input[name="batchFormat"]:checked');
        const formats = Array.from(formatCheckboxes).map(cb => cb.value);

        return {
            model: modelSelect.value,
            language: languageSelect.value,
            formats: formats.length > 0 ? formats : ['srt'],
            bilingual: bilingualCheckbox.checked,
            style: styleSelect.value,
            font_size: parseInt(fontSize.value) || 48,
            position: positionSelect.value,
            embed_video: false,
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
        const progressSection = document.getElementById('batchProgressSection');
        const resultSection = document.getElementById('batchResultSection');
        const successCount = document.getElementById('batchSuccess');
        const failedCount = document.getElementById('batchFailed');
        const totalTime = document.getElementById('batchTotalTime');
        const resultList = document.getElementById('batchResultList');

        progressSection.classList.add('hidden');
        resultSection.classList.remove('hidden');

        if (task.result) {
            successCount.textContent = task.result.processed_files || 0;
            failedCount.textContent = task.result.failed_files || 0;
        } else {
            successCount.textContent = task.status === 'completed' ? this.selectedFiles.length : 0;
            failedCount.textContent = task.status === 'failed' ? this.selectedFiles.length : 0;
        }

        totalTime.textContent = this.formatDuration(task.duration || 0);

        resultList.innerHTML = '';

        if (task.result && task.result.results) {
            task.result.results.forEach((result, index) => {
                const item = document.createElement('div');
                item.className = 'flex items-center justify-between p-3 bg-gray-50 rounded-lg';

                const filename = this.extractFilename(result.input_path || 'unknown');

                item.innerHTML = `
                    <div class="flex items-center">
                        <i class="ri-checkbox-circle-line text-green-500 text-xl mr-3"></i>
                        <div>
                            <p class="font-medium text-gray-900 text-sm">${filename}</p>
                            <p class="text-xs text-green-600">${result.segment_count || 0} 段字幕 · ${result.total_characters || 0} 字</p>
                        </div>
                    </div>
                `;

                resultList.appendChild(item);
            });

            if (task.result.errors && task.result.errors.length > 0) {
                task.result.errors.forEach(err => {
                    const item = document.createElement('div');
                    item.className = 'flex items-center justify-between p-3 bg-red-50 rounded-lg';

                    item.innerHTML = `
                        <div class="flex items-center">
                            <i class="ri-close-circle-line text-red-500 text-xl mr-3"></i>
                            <div>
                                <p class="font-medium text-gray-900 text-sm">${this.extractFilename(err.file || 'unknown')}</p>
                                <p class="text-xs text-red-600">${err.error || '处理失败'}</p>
                            </div>
                        </div>
                    `;

                    resultList.appendChild(item);
                });
            }
        } else if (task.status === 'completed') {
            this.selectedFiles.forEach(file => {
                const item = document.createElement('div');
                item.className = 'flex items-center justify-between p-3 bg-gray-50 rounded-lg';

                item.innerHTML = `
                    <div class="flex items-center">
                        <i class="ri-checkbox-circle-line text-green-500 text-xl mr-3"></i>
                        <div>
                            <p class="font-medium text-gray-900 text-sm">${file.name}</p>
                            <p class="text-xs text-green-600">处理完成</p>
                        </div>
                    </div>
                `;

                resultList.appendChild(item);
            });
        }

        this.showNotification('批量处理完成！', 'success');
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

    reset() {
        this.taskId = null;
        this.selectedFiles = [];
        
        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }

        const progressSection = document.getElementById('batchProgressSection');
        const resultSection = document.getElementById('batchResultSection');
        const batchFileList = document.getElementById('batchFileList');
        const startButton = document.getElementById('batchStartButton');
        const fileInput = document.getElementById('batchFileInput');

        progressSection.classList.add('hidden');
        resultSection.classList.add('hidden');
        batchFileList.classList.add('hidden');
        startButton.disabled = true;
        startButton.classList.remove('button-loading');
        startButton.innerHTML = '<i class="ri-play-circle-line mr-2"></i>开始批量处理';
        fileInput.value = '';

        this.renderFileList();
    }

    formatFileSize(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2) + ' ' + sizes[i];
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

        const icons = {
            'info': 'ri-information-line text-blue-500',
            'success': 'ri-checkbox-circle-line text-green-500',
            'error': 'ri-error-warning-line text-red-500',
            'warning': 'ri-alert-line text-yellow-500'
        };

        const borders = {
            'info': 'border-l-blue-500',
            'success': 'border-l-green-500',
            'error': 'border-l-red-500',
            'warning': 'border-l-yellow-500'
        };

        notificationText.textContent = message;
        notificationIcon.className = icons[type] + ' text-xl mr-3';
        
        const notificationDiv = notification.querySelector('div');
        notificationDiv.className = `bg-white rounded-lg shadow-lg p-4 border-l-4 ${borders[type]} flex items-center`;

        notification.classList.remove('hidden');

        setTimeout(() => {
            notification.classList.add('hidden');
        }, 3000);
    }
}

const batchProcessor = new BatchProcessor();
