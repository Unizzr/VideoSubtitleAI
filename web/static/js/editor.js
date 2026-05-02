class SubtitleEditor {
    constructor() {
        this.taskId = null;
        this.subtitles = [];
        this.originalSubtitles = [];
        this.selectedIndices = new Set();
        this.editingIndex = null;
        this.history = [];
        this.historyIndex = -1;
        this.ws = null;
        this.videoElement = null;
        this.isPlaying = false;
        this.currentSubtitleIndex = -1;
        this.duration = 0;
        
        this.init();
    }

    init() {
        this.taskId = this.getQueryParam('task_id');
        this.bindEvents();
        this.initVideoPlayer();
        this.loadSubtitles();
    }

    initVideoPlayer() {
        const video = document.getElementById('videoPlayer');
        const placeholder = document.getElementById('videoPlaceholder');
        
        if (!video) {
            console.error('[Editor] 未找到 video 元素');
            return;
        }
        
        this.videoElement = video;
        
        video.addEventListener('timeupdate', () => this.onTimeUpdate());
        video.addEventListener('loadedmetadata', () => {
            this.duration = video.duration;
            const timeSlider = document.getElementById('timeSlider');
            if (timeSlider) {
                timeSlider.max = this.duration;
            }
            this.updateTimeDisplay();
        });
        video.addEventListener('play', () => {
            this.isPlaying = true;
            this.updatePlayButton();
        });
        video.addEventListener('pause', () => {
            this.isPlaying = false;
            this.updatePlayButton();
        });
    }

    getQueryParam(name) {
        const urlParams = new URLSearchParams(window.location.search);
        return urlParams.get(name);
    }

    bindEvents() {
        const undoButton = document.getElementById('undoButton');
        const redoButton = document.getElementById('redoButton');
        const saveButton = document.getElementById('saveButton');
        const exportButton = document.getElementById('exportButton');
        const mergeSelected = document.getElementById('mergeSelected');
        const splitSelected = document.getElementById('splitSelected');
        const shiftEarlier = document.getElementById('shiftEarlier');
        const shiftLater = document.getElementById('shiftLater');
        const selectAll = document.getElementById('selectAll');
        const searchInput = document.getElementById('searchInput');
        const searchButton = document.getElementById('searchButton');
        const cancelSplit = document.getElementById('cancelSplit');
        const confirmSplit = document.getElementById('confirmSplit');
        const cancelExport = document.getElementById('cancelExport');
        const confirmExport = document.getElementById('confirmExport');

        undoButton.addEventListener('click', () => this.undo());
        redoButton.addEventListener('click', () => this.redo());
        saveButton.addEventListener('click', () => this.save());
        exportButton.addEventListener('click', () => this.showExportModal());
        mergeSelected.addEventListener('click', () => this.mergeSelectedSubtitles());
        splitSelected.addEventListener('click', () => this.showSplitModal());
        shiftEarlier.addEventListener('click', () => this.shiftTime(-1));
        shiftLater.addEventListener('click', () => this.shiftTime(1));
        selectAll.addEventListener('change', (e) => this.toggleSelectAll(e.target.checked));
        searchButton.addEventListener('click', () => this.search());
        searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.search();
        });
        cancelSplit.addEventListener('click', () => this.hideSplitModal());
        confirmSplit.addEventListener('click', () => this.confirmSplitSubtitle());
        cancelExport.addEventListener('click', () => this.hideExportModal());
        confirmExport.addEventListener('click', () => this.exportSubtitles());

        this.bindVideoEvents();
        this.bindStyleEvents();
    }

    bindVideoEvents() {
        const playPauseBtn = document.getElementById('playPauseButton');
        const timeSlider = document.getElementById('timeSlider');

        if (playPauseBtn) {
            playPauseBtn.addEventListener('click', () => {
                if (!this.videoElement) return;
                if (this.isPlaying) {
                    this.videoElement.pause();
                } else {
                    this.videoElement.play();
                }
            });
        }

        if (timeSlider) {
            timeSlider.addEventListener('input', (e) => {
                if (!this.videoElement) return;
                const newTime = parseFloat(e.target.value);
                this.videoElement.currentTime = newTime;
            });
        }
    }

    bindStyleEvents() {
        const styleInputs = [
            'editorFontSize', 'editorFontColor', 'editorOutlineColor',
            'editorPosition', 'editorOutlineWidth', 'editorMarginV'
        ];

        styleInputs.forEach(id => {
            const el = document.getElementById(id);
            if (el) {
                el.addEventListener('input', () => this.updateStylePreview());
                el.addEventListener('change', () => this.updateStylePreview());
            }
        });
        
        this.updateStylePreview();
    }

    updateStylePreview() {
        const fontSize = parseInt(document.getElementById('editorFontSize')?.value) || 48;
        const fontColor = document.getElementById('editorFontColor')?.value || '#FFFFFF';
        const outlineColor = document.getElementById('editorOutlineColor')?.value || '#000000';
        const outlineWidth = parseInt(document.getElementById('editorOutlineWidth')?.value) || 2;
        const position = document.getElementById('editorPosition')?.value || 'bottom';
        const marginV = parseInt(document.getElementById('editorMarginV')?.value) || 40;

        const fontColorValueEl = document.getElementById('fontColorValue');
        const outlineColorValueEl = document.getElementById('outlineColorValue');
        
        if (fontColorValueEl) {
            fontColorValueEl.textContent = fontColor;
        }
        if (outlineColorValueEl) {
            outlineColorValueEl.textContent = outlineColor;
        }

        const previewText = document.getElementById('previewText');
        if (previewText) {
            const previewSize = Math.min(Math.round(fontSize / 1.5), 36);
            previewText.style.fontSize = `${previewSize}px`;
            previewText.style.color = fontColor;
            previewText.style.fontWeight = 'bold';
            
            const shadowSize = Math.max(1, Math.round(outlineWidth / 2));
            previewText.style.textShadow = `
                ${shadowSize}px ${shadowSize}px 0 ${outlineColor},
                -${shadowSize}px -${shadowSize}px 0 ${outlineColor},
                ${shadowSize}px -${shadowSize}px 0 ${outlineColor},
                -${shadowSize}px ${shadowSize}px 0 ${outlineColor}
            `;
        }

        this.updateSubtitleOverlayStyle();
    }

    updateSubtitleOverlayStyle() {
        const fontSize = parseInt(document.getElementById('editorFontSize')?.value) || 48;
        const fontColor = document.getElementById('editorFontColor')?.value || '#FFFFFF';
        const outlineColor = document.getElementById('editorOutlineColor')?.value || '#000000';
        const outlineWidth = parseInt(document.getElementById('editorOutlineWidth')?.value) || 2;
        const position = document.getElementById('editorPosition')?.value || 'bottom';
        const marginV = parseInt(document.getElementById('editorMarginV')?.value) || 40;

        const subtitleOverlay = document.getElementById('subtitleOverlay');
        const subtitleText = document.getElementById('currentSubtitleText');
        
        if (subtitleOverlay) {
            subtitleOverlay.style.left = '0';
            subtitleOverlay.style.right = '0';
            subtitleOverlay.style.textAlign = 'center';
            subtitleOverlay.style.paddingLeft = '32px';
            subtitleOverlay.style.paddingRight = '32px';
            subtitleOverlay.style.pointerEvents = 'none';
            subtitleOverlay.style.position = 'absolute';
            
            if (position === 'top') {
                subtitleOverlay.style.top = `${marginV + 10}px`;
                subtitleOverlay.style.bottom = 'auto';
            } else if (position === 'middle') {
                subtitleOverlay.style.top = '50%';
                subtitleOverlay.style.bottom = 'auto';
                subtitleOverlay.style.transform = 'translateY(-50%)';
            } else {
                subtitleOverlay.style.bottom = `${marginV + 50}px`;
                subtitleOverlay.style.top = 'auto';
                subtitleOverlay.style.transform = 'none';
            }
        }
        
        if (subtitleText) {
            const videoPreview = document.getElementById('videoPreview');
            const previewHeight = videoPreview ? videoPreview.offsetHeight : 360;
            const scaledFontSize = Math.min(fontSize, Math.round(previewHeight / 10));
            
            subtitleText.style.fontSize = `${scaledFontSize}px`;
            subtitleText.style.color = fontColor;
            subtitleText.style.fontWeight = 'bold';
            subtitleText.style.display = 'none';
            subtitleText.style.backgroundColor = 'transparent';
            subtitleText.style.padding = '4px 8px';
            subtitleText.style.borderRadius = '2px';
            
            const shadowSize = Math.max(1, Math.round(outlineWidth / 2));
            subtitleText.style.textShadow = `
                ${shadowSize}px ${shadowSize}px 0 ${outlineColor},
                -${shadowSize}px -${shadowSize}px 0 ${outlineColor},
                ${shadowSize}px -${shadowSize}px 0 ${outlineColor},
                -${shadowSize}px ${shadowSize}px 0 ${outlineColor}
            `;
        }
    }

    updateCurrentSubtitle(index) {
        const subtitleText = document.getElementById('currentSubtitleText');
        if (!subtitleText) return;
        
        if (index >= 0 && index < this.subtitles.length) {
            const sub = this.subtitles[index];
            
            let displayHtml = '';
            
            if (sub.is_bilingual) {
                const text_zh = sub.text_zh || '';
                const text_en = sub.text_en || '';
                
                const has_zh = text_zh.trim().length > 0;
                const has_en = text_en.trim().length > 0;
                
                if (has_zh && has_en) {
                    displayHtml = `<div style="margin-bottom: 4px;">${this.escapeHtml(text_zh)}</div><div style="opacity: 0.8; font-size: 0.75em;">${this.escapeHtml(text_en)}</div>`;
                } else if (has_zh) {
                    displayHtml = `<div>${this.escapeHtml(text_zh)}</div>`;
                } else if (has_en) {
                    displayHtml = `<div>${this.escapeHtml(text_en)}</div>`;
                } else {
                    displayHtml = `<div>${this.escapeHtml(sub.text)}</div>`;
                }
            } else {
                displayHtml = `<div>${this.escapeHtml(sub.text)}</div>`;
            }
            
            subtitleText.innerHTML = displayHtml;
            subtitleText.style.display = 'inline-block';
            
            this.updateSubtitleOverlayStyle();
        } else {
            subtitleText.innerHTML = '';
            subtitleText.style.display = 'none';
        }
    }

    async loadSubtitles() {
        if (!this.taskId) {
            this.showNotification('未找到任务ID', 'error');
            return;
        }

        try {
            const response = await fetch(`/api/tasks/${this.taskId}`);
            if (!response.ok) {
                throw new Error('获取任务数据失败');
            }

            const task = await response.json();
            
            console.log('[Editor] 加载任务数据:', task);
            
            let segments = [];
            
            if (task.result && task.result.subtitle_document && task.result.subtitle_document.segments) {
                segments = task.result.subtitle_document.segments;
                console.log('[Editor] 从 subtitle_document 加载:', segments.length, '段');
            } else if (task.result && task.result.segments) {
                segments = task.result.segments;
                console.log('[Editor] 从 result.segments 加载:', segments.length, '段');
            } else if (task.result && task.result.document_json) {
                try {
                    const doc = JSON.parse(task.result.document_json);
                    segments = doc.segments || [];
                    console.log('[Editor] 从 document_json 加载:', segments.length, '段');
                } catch (e) {
                    console.error('[Editor] 解析 document_json 失败:', e);
                }
            }
            
            this.subtitles = segments.map((seg, index) => ({
                id: seg.id !== undefined ? seg.id : index,
                start: seg.start !== undefined ? seg.start : 0,
                end: seg.end !== undefined ? seg.end : 0,
                text: seg.text || '',
                text_zh: seg.text_zh || '',
                text_en: seg.text_en || '',
                is_bilingual: seg.is_bilingual || false,
                language: seg.language || 'unknown'
            }));
            
            this.originalSubtitles = JSON.parse(JSON.stringify(this.subtitles));
            
            console.log('[Editor] 处理后的字幕:', this.subtitles.length, '段');

            this.renderSubtitles();
            this.updateStats();
            this.saveState();
            
            this.loadVideoPreview(task);

        } catch (error) {
            console.error('[Editor] 加载失败:', error);
            this.showNotification('加载失败: ' + error.message, 'error');
            this.renderEmptyState();
        }
    }

    async loadVideoPreview(task) {
        if (!this.videoElement || !task.input_files || task.input_files.length === 0) {
            console.log('[Editor] 没有视频文件可加载');
            return;
        }
        
        const inputFile = task.input_files[0];
        if (!inputFile) return;
        
        const filePath = inputFile.replace(/\\/g, '/');
        const fileName = filePath.split('/').pop();
        
        const videoUrl = `/api/video/${this.taskId}/${fileName}`;
        
        console.log('[Editor] 尝试加载视频:', videoUrl);
        
        this.videoElement.src = videoUrl;
        this.videoElement.load();
        
        this.videoElement.style.display = 'block';
        
        const placeholder = document.getElementById('videoPlaceholder');
        if (placeholder) {
            placeholder.style.display = 'none';
        }
    }

    onTimeUpdate() {
        if (!this.videoElement || this.subtitles.length === 0) return;
        
        const currentTime = this.videoElement.currentTime;
        
        const timeSlider = document.getElementById('timeSlider');
        if (timeSlider) {
            timeSlider.value = currentTime;
        }
        
        this.updateTimeDisplay();
        
        let foundIndex = -1;
        for (let i = 0; i < this.subtitles.length; i++) {
            const sub = this.subtitles[i];
            if (currentTime >= sub.start && currentTime <= sub.end) {
                foundIndex = i;
                break;
            }
        }
        
        if (foundIndex !== this.currentSubtitleIndex) {
            this.currentSubtitleIndex = foundIndex;
            this.updateCurrentSubtitle(foundIndex);
            this.highlightSubtitleRow(foundIndex);
        }
    }

    updateCurrentSubtitle(index) {
        const subtitleText = document.getElementById('currentSubtitleText');
        if (!subtitleText) return;
        
        if (index >= 0 && index < this.subtitles.length) {
            const sub = this.subtitles[index];
            
            if (sub.is_bilingual) {
                const text_zh = sub.text_zh || '';
                const text_en = sub.text_en || '';
                
                const has_zh = text_zh.trim().length > 0;
                const has_en = text_en.trim().length > 0;
                
                if (has_zh && has_en) {
                    subtitleText.innerHTML = `<div>${this.escapeHtml(text_zh)}</div><div class="text-sm opacity-80 mt-1">${this.escapeHtml(text_en)}</div>`;
                } else if (has_zh) {
                    subtitleText.innerHTML = `<div>${this.escapeHtml(text_zh)}</div>`;
                } else if (has_en) {
                    subtitleText.innerHTML = `<div>${this.escapeHtml(text_en)}</div>`;
                } else {
                    subtitleText.innerHTML = `<div>${this.escapeHtml(sub.text)}</div>`;
                }
            } else {
                subtitleText.innerHTML = `<div>${this.escapeHtml(sub.text)}</div>`;
            }
            
            subtitleText.style.display = 'block';
        } else {
            subtitleText.innerHTML = '';
            subtitleText.style.display = 'none';
        }
    }

    highlightSubtitleRow(index) {
        const rows = document.querySelectorAll('.editor-row');
        rows.forEach((row, i) => {
            if (i === index) {
                row.classList.add('bg-blue-50');
            } else {
                if (!this.selectedIndices.has(i)) {
                    row.classList.remove('bg-blue-50');
                }
            }
        });
    }

    updatePlayButton() {
        const playPauseBtn = document.getElementById('playPauseButton');
        if (!playPauseBtn) return;
        
        const icon = playPauseBtn.querySelector('i');
        if (this.isPlaying) {
            icon.className = 'ri-pause-fill text-xl';
        } else {
            icon.className = 'ri-play-fill text-xl';
        }
    }

    updateTimeDisplay() {
        const timeDisplay = document.getElementById('timeDisplay');
        if (!timeDisplay) return;
        
        const current = this.videoElement ? this.videoElement.currentTime : 0;
        const total = this.duration || 0;
        
        timeDisplay.textContent = `${this.formatTime(current)} / ${this.formatTime(total)}`;
    }

    renderSubtitles() {
        const subtitleList = document.getElementById('subtitleList');
        
        if (this.subtitles.length === 0) {
            this.renderEmptyState();
            return;
        }

        subtitleList.innerHTML = '';

        this.subtitles.forEach((sub, index) => {
            const row = document.createElement('tr');
            row.className = `editor-row hover:bg-gray-50 transition-colors ${this.selectedIndices.has(index) ? 'selected bg-blue-50' : ''}`;
            row.dataset.index = index;

            const combinedText = sub.is_bilingual 
                ? (sub.text_zh || sub.text_en || sub.text)
                : sub.text;

            row.innerHTML = `
                <td class="px-2 py-3">
                    <input type="checkbox" class="subtitle-checkbox rounded" 
                           ${this.selectedIndices.has(index) ? 'checked' : ''} 
                           data-index="${index}">
                </td>
                <td class="px-2 py-3 text-sm text-gray-500 font-mono">${index + 1}</td>
                <td class="px-2 py-3">
                    <input type="text" class="time-input-editor w-full" 
                           value="${this.formatTime(sub.start)}" 
                           data-index="${index}" data-field="start">
                </td>
                <td class="px-2 py-3">
                    <input type="text" class="time-input-editor w-full" 
                           value="${this.formatTime(sub.end)}" 
                           data-index="${index}" data-field="end">
                </td>
                <td class="px-2 py-3">
                    <div class="subtitle-text-display cursor-pointer" data-index="${index}">
                        ${this._getSegmentDisplayHtml(sub)}
                    </div>
                    <textarea class="editor-textarea hidden" data-index="${index}">${combinedText}</textarea>
                </td>
                <td class="px-2 py-3">
                    <div class="flex items-center space-x-1">
                        <button class="action-btn edit" title="编辑文本" data-action="edit" data-index="${index}">
                            <i class="ri-edit-line"></i>
                        </button>
                        <button class="action-btn split" title="拆分" data-action="split" data-index="${index}">
                            <i class="ri-scissors-line"></i>
                        </button>
                        <button class="action-btn merge" title="与下一条合并" data-action="merge" data-index="${index}">
                            <i class="ri-merge-cells-horizontal-line"></i>
                        </button>
                        <button class="action-btn delete" title="删除" data-action="delete" data-index="${index}">
                            <i class="ri-delete-bin-line"></i>
                        </button>
                    </div>
                </td>
            `;

            subtitleList.appendChild(row);
        });

        this.bindTableEvents();
    }

    bindTableEvents() {
        const subtitleList = document.getElementById('subtitleList');

        subtitleList.addEventListener('change', (e) => {
            if (e.target.classList.contains('subtitle-checkbox')) {
                const index = parseInt(e.target.dataset.index);
                if (e.target.checked) {
                    this.selectedIndices.add(index);
                } else {
                    this.selectedIndices.delete(index);
                }
                this.updateSelectionUI();
            }
        });

        subtitleList.addEventListener('blur', (e) => {
            if (e.target.classList.contains('time-input-editor')) {
                this.handleTimeChange(e.target);
            }
        }, true);

        subtitleList.addEventListener('keydown', (e) => {
            if (e.target.classList.contains('time-input-editor') && e.key === 'Enter') {
                e.target.blur();
            }
        });

        subtitleList.addEventListener('click', (e) => {
            const actionBtn = e.target.closest('[data-action]');
            if (actionBtn) {
                const action = actionBtn.dataset.action;
                const index = parseInt(actionBtn.dataset.index);
                this.handleAction(action, index);
                return;
            }

            const textDisplay = e.target.closest('.subtitle-text-display');
            if (textDisplay) {
                const index = parseInt(textDisplay.dataset.index);
                this.startEditing(index);
            }
        });

        subtitleList.addEventListener('keydown', (e) => {
            if (e.target.classList.contains('editor-textarea') && e.key === 'Escape') {
                this.cancelEditing();
            }
        });

        subtitleList.addEventListener('blur', (e) => {
            if (e.target.classList.contains('editor-textarea')) {
                this.finishEditing();
            }
        }, true);
    }

    handleTimeChange(input) {
        const index = parseInt(input.dataset.index);
        const field = input.dataset.field;
        const newTimeStr = input.value;

        try {
            const newSeconds = this.parseTime(newTimeStr);
            if (!isNaN(newSeconds)) {
                if (this.subtitles[index][field] !== newSeconds) {
                    this.saveState();
                    this.subtitles[index][field] = newSeconds;
                    this.updateStats();
                    this.showNotification('时间已更新', 'info');
                }
            } else {
                throw new Error('无效的时间格式');
            }
        } catch (error) {
            input.value = this.formatTime(this.subtitles[index][field]);
            this.showNotification('无效的时间格式', 'error');
        }
    }

    handleAction(action, index) {
        switch (action) {
            case 'edit':
                this.startEditing(index);
                break;
            case 'split':
                this.splitIndex = index;
                this.showSplitModal();
                break;
            case 'merge':
                this.mergeWithNext(index);
                break;
            case 'delete':
                this.deleteSubtitle(index);
                break;
        }
    }

    startEditing(index) {
        if (this.editingIndex !== null) {
            this.finishEditing();
        }

        this.editingIndex = index;
        const row = document.querySelector(`tr[data-index="${index}"]`);
        if (!row) return;

        const display = row.querySelector('.subtitle-text-display');
        const textarea = row.querySelector('.editor-textarea');
        
        if (display && textarea) {
            display.classList.add('hidden');
            textarea.classList.remove('hidden');
            textarea.focus();
            textarea.select();
        }
    }

    finishEditing() {
        if (this.editingIndex === null) return;

        const row = document.querySelector(`tr[data-index="${this.editingIndex}"]`);
        if (!row) {
            this.editingIndex = null;
            return;
        }

        const display = row.querySelector('.subtitle-text-display');
        const textarea = row.querySelector('.editor-textarea');
        
        if (display && textarea) {
            const newText = textarea.value.trim();
            
            if (newText !== this.subtitles[this.editingIndex].text) {
                this.saveState();
                this.subtitles[this.editingIndex].text = newText;
                display.innerHTML = this.escapeHtml(newText);
                this.updateStats();
            }

            textarea.classList.add('hidden');
            display.classList.remove('hidden');
        }

        this.editingIndex = null;
    }

    cancelEditing() {
        if (this.editingIndex === null) return;

        const row = document.querySelector(`tr[data-index="${this.editingIndex}"]`);
        if (!row) {
            this.editingIndex = null;
            return;
        }

        const display = row.querySelector('.subtitle-text-display');
        const textarea = row.querySelector('.editor-textarea');
        
        if (display && textarea) {
            textarea.value = this.subtitles[this.editingIndex].text;
            textarea.classList.add('hidden');
            display.classList.remove('hidden');
        }

        this.editingIndex = null;
    }

    toggleSelectAll(checked) {
        const checkboxes = document.querySelectorAll('.subtitle-checkbox');
        checkboxes.forEach(cb => {
            cb.checked = checked;
            const index = parseInt(cb.dataset.index);
            if (checked) {
                this.selectedIndices.add(index);
            } else {
                this.selectedIndices.delete(index);
            }
        });

        this.updateSelectionUI();
    }

    updateSelectionUI() {
        const mergeBtn = document.getElementById('mergeSelected');
        const splitBtn = document.getElementById('splitSelected');

        const hasSelection = this.selectedIndices.size > 0;
        const canMerge = this.selectedIndices.size >= 2;

        mergeBtn.disabled = !canMerge;
        splitBtn.disabled = !hasSelection;

        const selectAll = document.getElementById('selectAll');
        const totalCheckboxes = document.querySelectorAll('.subtitle-checkbox').length;
        selectAll.checked = this.selectedIndices.size === totalCheckboxes && totalCheckboxes > 0;
    }

    mergeSelectedSubtitles() {
        if (this.selectedIndices.size < 2) {
            this.showNotification('请至少选择两条字幕进行合并', 'warning');
            return;
        }

        const sortedIndices = Array.from(this.selectedIndices).sort((a, b) => a - b);
        
        const firstIndex = sortedIndices[0];
        const lastIndex = sortedIndices[sortedIndices.length - 1];

        if (lastIndex - firstIndex + 1 !== sortedIndices.length) {
            this.showNotification('请选择连续的字幕段进行合并', 'warning');
            return;
        }

        this.saveState();

        const mergedText = sortedIndices
            .map(i => this.subtitles[i].text)
            .join(' ');

        this.subtitles[firstIndex].text = mergedText;
        this.subtitles[firstIndex].end = this.subtitles[lastIndex].end;

        for (let i = sortedIndices.length - 1; i > 0; i--) {
            this.subtitles.splice(sortedIndices[i], 1);
        }

        this.selectedIndices.clear();
        this.selectedIndices.add(firstIndex);

        this.renderSubtitles();
        this.updateStats();
        this.showNotification('已合并 ' + sortedIndices.length + ' 条字幕', 'success');
    }

    mergeWithNext(index) {
        if (index >= this.subtitles.length - 1) {
            this.showNotification('没有下一条字幕可以合并', 'warning');
            return;
        }

        this.saveState();

        this.subtitles[index].text += ' ' + this.subtitles[index + 1].text;
        this.subtitles[index].end = this.subtitles[index + 1].end;
        this.subtitles.splice(index + 1, 1);

        this.renderSubtitles();
        this.updateStats();
        this.showNotification('已合并字幕', 'success');
    }

    showSplitModal() {
        const modal = document.getElementById('splitModal');
        const timeRange = document.getElementById('splitTimeRange');
        
        if (this.splitIndex !== undefined) {
            const sub = this.subtitles[this.splitIndex];
            timeRange.textContent = `${this.formatTime(sub.start)} - ${this.formatTime(sub.end)}`;
        }

        modal.classList.remove('hidden');
    }

    hideSplitModal() {
        const modal = document.getElementById('splitModal');
        modal.classList.add('hidden');
        this.splitIndex = undefined;
    }

    confirmSplitSubtitle() {
        if (this.splitIndex === undefined) return;

        const timeInput = document.getElementById('splitTimeInput');
        const splitTimeStr = timeInput.value.trim();

        try {
            let splitSeconds;
            
            if (splitTimeStr.includes(':')) {
                splitSeconds = this.parseTime(splitTimeStr);
            } else {
                splitSeconds = parseFloat(splitTimeStr);
            }

            if (isNaN(splitSeconds)) {
                throw new Error('无效的时间格式');
            }

            const sub = this.subtitles[this.splitIndex];
            
            if (splitSeconds <= sub.start || splitSeconds >= sub.end) {
                throw new Error('拆分时间必须在字幕时间范围内');
            }

            this.saveState();

            const duration = sub.end - sub.start;
            const ratio = (splitSeconds - sub.start) / duration;
            const splitPos = Math.floor(sub.text.length * ratio);

            const punctuations = ['。', '！', '？', '，', '；', '：', '.', '!', '?', ',', ';', ':', ' '];
            let adjustedPos = splitPos;

            for (let i = splitPos; i < Math.min(splitPos + 20, sub.text.length); i++) {
                if (punctuations.includes(sub.text[i])) {
                    adjustedPos = i + 1;
                    break;
                }
            }

            for (let i = splitPos - 1; i > Math.max(0, splitPos - 20); i--) {
                if (punctuations.includes(sub.text[i])) {
                    adjustedPos = i + 1;
                    break;
                }
            }

            const text1 = sub.text.substring(0, adjustedPos).trim();
            const text2 = sub.text.substring(adjustedPos).trim();

            const newSubtitle = {
                id: this.splitIndex + 1,
                start: splitSeconds,
                end: sub.end,
                text: text2 || sub.text,
                language: sub.language,
                text_zh: sub.text_zh,
                text_en: sub.text_en,
                is_bilingual: sub.is_bilingual
            };

            sub.end = splitSeconds;
            sub.text = text1 || sub.text;

            this.subtitles.splice(this.splitIndex + 1, 0, newSubtitle);

            this.hideSplitModal();
            this.renderSubtitles();
            this.updateStats();
            this.showNotification('已拆分字幕', 'success');

        } catch (error) {
            this.showNotification('拆分失败: ' + error.message, 'error');
        }
    }

    deleteSubtitle(index) {
        if (!confirm('确定要删除这条字幕吗？')) return;

        this.saveState();
        this.subtitles.splice(index, 1);
        this.selectedIndices.delete(index);

        this.renderSubtitles();
        this.updateStats();
        this.showNotification('已删除字幕', 'info');
    }

    shiftTime(direction) {
        const shiftInput = document.getElementById('shiftSeconds');
        const shiftSeconds = parseFloat(shiftInput.value) || 0.5;
        const actualShift = shiftSeconds * direction;

        if (this.selectedIndices.size === 0) {
            this.showNotification('请先选择要调整时间的字幕', 'warning');
            return;
        }

        this.saveState();

        this.selectedIndices.forEach(index => {
            if (index >= 0 && index < this.subtitles.length) {
                this.subtitles[index].start = Math.max(0, this.subtitles[index].start + actualShift);
                this.subtitles[index].end = Math.max(0, this.subtitles[index].end + actualShift);
            }
        });

        this.renderSubtitles();
        this.updateStats();
        
        const action = direction < 0 ? '提前' : '延后';
        this.showNotification(`已将选中字幕${action} ${shiftSeconds} 秒`, 'success');
    }

    saveState() {
        this.history = this.history.slice(0, this.historyIndex + 1);
        this.history.push(JSON.parse(JSON.stringify(this.subtitles)));
        this.historyIndex = this.history.length - 1;
        
        this.updateUndoRedoButtons();
    }

    undo() {
        if (this.historyIndex > 0) {
            this.historyIndex--;
            this.subtitles = JSON.parse(JSON.stringify(this.history[this.historyIndex]));
            this.renderSubtitles();
            this.updateStats();
            this.updateUndoRedoButtons();
            this.showNotification('已撤销', 'info');
        }
    }

    redo() {
        if (this.historyIndex < this.history.length - 1) {
            this.historyIndex++;
            this.subtitles = JSON.parse(JSON.stringify(this.history[this.historyIndex]));
            this.renderSubtitles();
            this.updateStats();
            this.updateUndoRedoButtons();
            this.showNotification('已重做', 'info');
        }
    }

    updateUndoRedoButtons() {
        const undoBtn = document.getElementById('undoButton');
        const redoBtn = document.getElementById('redoButton');

        undoBtn.disabled = this.historyIndex <= 0;
        redoBtn.disabled = this.historyIndex >= this.history.length - 1;
    }

    search() {
        const searchInput = document.getElementById('searchInput');
        const query = searchInput.value.trim().toLowerCase();

        if (!query) {
            this.renderSubtitles();
            return;
        }

        const matches = this.subtitles.filter(sub => 
            sub.text.toLowerCase().includes(query)
        );

        if (matches.length === 0) {
            this.showNotification('未找到匹配的字幕', 'warning');
            return;
        }

        this.highlightMatches(query);
        this.showNotification(`找到 ${matches.length} 条匹配的字幕`, 'info');
    }

    highlightMatches(query) {
        const rows = document.querySelectorAll('.editor-row');
        rows.forEach(row => {
            const textDisplay = row.querySelector('.subtitle-text-display');
            if (textDisplay) {
                const index = parseInt(row.dataset.index);
                const sub = this.subtitles[index];
                
                if (sub.text.toLowerCase().includes(query.toLowerCase())) {
                    row.classList.add('bg-yellow-50');
                    const regex = new RegExp(`(${this.escapeRegex(query)})`, 'gi');
                    textDisplay.innerHTML = sub.text.replace(regex, '<span class="highlight-text">$1</span>');
                } else {
                    row.classList.remove('bg-yellow-50');
                }
            }
        });
    }

    getCurrentStyle() {
        const fontSize = document.getElementById('editorFontSize')?.value || 48;
        const fontColor = document.getElementById('editorFontColor')?.value || '#FFFFFF';
        const outlineColor = document.getElementById('editorOutlineColor')?.value || '#000000';
        const outlineWidth = document.getElementById('editorOutlineWidth')?.value || 2;
        const position = document.getElementById('editorPosition')?.value || 'bottom';
        const marginV = document.getElementById('editorMarginV')?.value || 40;
        
        return {
            font_name: 'Microsoft YaHei',
            font_size: parseInt(fontSize),
            font_color: fontColor,
            outline_color: outlineColor,
            outline_width: parseInt(outlineWidth),
            position: position,
            margin_v: parseInt(marginV)
        };
    }

    hexToAssColor(hexColor, alpha = "00") {
        hexColor = hexColor.trim().replace('#', '');
        if (hexColor.length === 3) {
            hexColor = hexColor.split('').map(c => c + c).join('');
        }
        if (hexColor.length !== 6) {
            return '&H00FFFFFF';
        }
        const r = hexColor.substring(0, 2);
        const g = hexColor.substring(2, 4);
        const b = hexColor.substring(4, 6);
        return `&H${alpha}${b}${g}${r}`;
    }

    async save() {
        if (!this.taskId) {
            this.showNotification('没有可保存的任务', 'error');
            return;
        }

        try {
            const style = this.getCurrentStyle();
            
            const saveData = {
                segments: this.subtitles,
                output_formats: ['srt', 'ass', 'vtt'],
                style: style
            };

            console.log('[Editor] 保存数据:', saveData);

            const response = await fetch(`/api/editor/${this.taskId}/save`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(saveData)
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || '保存失败');
            }

            const result = await response.json();
            this.showNotification('保存成功！', 'success');

        } catch (error) {
            console.error('[Editor] 保存失败:', error);
            this.showNotification('保存失败: ' + error.message, 'error');
        }
    }

    showExportModal() {
        const modal = document.getElementById('exportModal');
        modal.classList.remove('hidden');
    }

    hideExportModal() {
        const modal = document.getElementById('exportModal');
        modal.classList.add('hidden');
    }

    async exportSubtitles() {
        const selectedFormat = document.querySelector('input[name="exportFormat"]:checked')?.value || 'srt';
        
        if (!this.taskId) {
            await this.quickExport(selectedFormat);
            return;
        }

        try {
            const style = this.getCurrentStyle();
            
            const saveData = {
                segments: this.subtitles,
                output_formats: ['srt', 'ass', 'vtt'],
                style: style
            };

            const response = await fetch(`/api/editor/${this.taskId}/save`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(saveData)
            });

            if (response.ok) {
                window.location.href = `/api/download/${this.taskId}/${selectedFormat}`;
                this.hideExportModal();
                this.showNotification('导出中...', 'info');
            }

        } catch (error) {
            this.quickExport(selectedFormat);
        }
    }

    quickExport(format) {
        let content = '';
        
        if (format === 'srt') {
            content = this.generateSRT();
        } else if (format === 'vtt') {
            content = this.generateVTT();
        } else if (format === 'ass') {
            content = this.generateASS();
        }

        const blob = new Blob(['\ufeff', content], { type: 'text/plain;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `subtitles.${format}`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

        this.hideExportModal();
        this.showNotification(`已导出 ${format.toUpperCase()} 格式`, 'success');
    }

    _getSegmentDisplayText(sub) {
        if (sub.is_bilingual) {
            const text_zh = sub.text_zh || '';
            const text_en = sub.text_en || '';
            
            const has_zh = text_zh.trim().length > 0;
            const has_en = text_en.trim().length > 0;
            
            if (has_zh && has_en) {
                return `${text_zh}\n${text_en}`;
            } else if (has_zh) {
                return text_zh;
            } else if (has_en) {
                return text_en;
            }
        }
        return sub.text;
    }

    _getSegmentDisplayHtml(sub) {
        if (sub.is_bilingual) {
            const text_zh = sub.text_zh || '';
            const text_en = sub.text_en || '';
            
            const has_zh = text_zh.trim().length > 0;
            const has_en = text_en.trim().length > 0;
            
            if (has_zh && has_en) {
                return `<div class="text-sm">
                    <span class="text-gray-800 font-medium">${this.escapeHtml(text_zh)}</span>
                    <br>
                    <span class="text-gray-500 text-xs">${this.escapeHtml(text_en)}</span>
                </div>`;
            } else if (has_zh) {
                return `<span class="text-gray-800">${this.escapeHtml(text_zh)}</span>`;
            } else if (has_en) {
                return `<span class="text-gray-800">${this.escapeHtml(text_en)}</span>`;
            }
        }
        return `<span class="text-gray-800">${this.escapeHtml(sub.text)}</span>`;
    }

    generateSRT() {
        let srt = '';
        
        this.subtitles.forEach((sub, index) => {
            const displayText = this._getSegmentDisplayText(sub);
            srt += `${index + 1}\n`;
            srt += `${this.formatTimeSRT(sub.start)} --> ${this.formatTimeSRT(sub.end)}\n`;
            srt += `${displayText}\n\n`;
        });

        return srt;
    }

    generateVTT() {
        let vtt = 'WEBVTT\n\n';
        
        this.subtitles.forEach((sub, index) => {
            const displayText = this._getSegmentDisplayText(sub);
            vtt += `${index + 1}\n`;
            vtt += `${this.formatTimeVTT(sub.start)} --> ${this.formatTimeVTT(sub.end)}\n`;
            vtt += `${displayText}\n\n`;
        });

        return vtt;
    }

    generateASS() {
        const style = this.getCurrentStyle();
        const primaryColor = this.hexToAssColor(style.font_color, '00');
        const outlineColor = this.hexToAssColor(style.outline_color, '00');
        
        const alignmentMap = { 'bottom': 2, 'middle': 5, 'top': 8 };
        const alignment = alignmentMap[style.position] || 2;
        
        let ass = `[Script Info]
; Script generated by VideoSubtitleAI
Title: Subtitles
Original Script: VideoSubtitleAI
ScriptType: v4.00+
Collisions: Normal
PlayResX: 1920
PlayResY: 1080
Timer: 100.0000

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,${style.font_name},${style.font_size},${primaryColor},&H000000FF,${outlineColor},&H00000000,0,0,0,0,100,100,0,0,1,${style.outline_width},1,${alignment},10,10,${style.margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
`;

        this.subtitles.forEach(sub => {
            const displayText = this._getSegmentDisplayText(sub);
            const assText = displayText.replace(/\n/g, '\\N');
            ass += `Dialogue: 0,${this.formatTimeASS(sub.start)},${this.formatTimeASS(sub.end)},Default,,0,0,0,,${assText}\n`;
        });

        return ass;
    }

    updateStats() {
        const statSegments = document.getElementById('statSegments');
        const statCharacters = document.getElementById('statCharacters');
        const statDuration = document.getElementById('statDuration');

        const totalChars = this.subtitles.reduce((sum, sub) => sum + sub.text.length, 0);
        const totalDuration = this.subtitles.length > 0 
            ? this.subtitles[this.subtitles.length - 1].end - this.subtitles[0].start 
            : 0;

        statSegments.textContent = this.subtitles.length;
        statCharacters.textContent = totalChars;
        statDuration.textContent = this.formatTime(totalDuration);
    }

    renderEmptyState() {
        const subtitleList = document.getElementById('subtitleList');
        subtitleList.innerHTML = `
            <tr>
                <td colspan="6" class="px-4 py-12 text-center text-gray-500">
                    <i class="ri-file-text-line text-4xl mb-3 text-gray-300"></i>
                    <p>暂无字幕数据</p>
                    <p class="text-sm mt-1">请先处理视频生成字幕</p>
                </td>
            </tr>
        `;
    }

    formatTime(seconds) {
        const hrs = Math.floor(seconds / 3600);
        const mins = Math.floor((seconds % 3600) / 60);
        const secs = Math.floor(seconds % 60);
        const ms = Math.floor((seconds % 1) * 1000);
        return `${hrs.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(3, '0')}`;
    }

    formatTimeSRT(seconds) {
        const hrs = Math.floor(seconds / 3600);
        const mins = Math.floor((seconds % 3600) / 60);
        const secs = Math.floor(seconds % 60);
        const ms = Math.floor((seconds % 1) * 1000);
        return `${hrs.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')},${ms.toString().padStart(3, '0')}`;
    }

    formatTimeVTT(seconds) {
        const hrs = Math.floor(seconds / 3600);
        const mins = Math.floor((seconds % 3600) / 60);
        const secs = Math.floor(seconds % 60);
        const ms = Math.floor((seconds % 1) * 1000);
        return `${hrs.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(3, '0')}`;
    }

    formatTimeASS(seconds) {
        const hrs = Math.floor(seconds / 3600);
        const mins = Math.floor((seconds % 3600) / 60);
        const secs = Math.floor(seconds % 60);
        const cs = Math.floor((seconds % 1) * 100);
        return `${hrs}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}.${cs.toString().padStart(2, '0')}`;
    }

    parseTime(timeStr) {
        timeStr = timeStr.trim();
        
        if (timeStr.includes(':')) {
            const parts = timeStr.split(':');
            let seconds = 0;
            
            if (parts.length === 3) {
                const hrs = parseInt(parts[0]) || 0;
                const mins = parseInt(parts[1]) || 0;
                const secParts = parts[2].split(/[,.]/);
                const secs = parseInt(secParts[0]) || 0;
                const ms = secParts[1] ? parseInt(secParts[1].padEnd(3, '0').substring(0, 3)) : 0;
                
                seconds = hrs * 3600 + mins * 60 + secs + ms / 1000;
            } else if (parts.length === 2) {
                const mins = parseInt(parts[0]) || 0;
                const secParts = parts[1].split(/[,.]/);
                const secs = parseInt(secParts[0]) || 0;
                const ms = secParts[1] ? parseInt(secParts[1].padEnd(3, '0').substring(0, 3)) : 0;
                
                seconds = mins * 60 + secs + ms / 1000;
            }
            
            return seconds;
        }
        
        return parseFloat(timeStr);
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    escapeRegex(string) {
        return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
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

const editor = new SubtitleEditor();
