/**
 * 流转时间线可视化组件
 * 垂直时间轴展示同意书状态变更历史
 */

const Timeline = {
    /**
     * 渲染垂直时间线
     * @param {HTMLElement} container - 容器元素
     * @param {Array} history - 状态变更历史
     * @param {string} currentState - 当前状态
     */
    renderVerticalTimeline(container, history, currentState) {
        if (!container || !history || history.length === 0) {
            container.innerHTML = '<p class="loading">暂无流转记录</p>';
            return;
        }

        // 定义状态样式
        const stateStyles = {
            'PENDING': { color: '#9e9e9e', bgColor: '#e0e0e0', icon: '📋' },
            'NURSE_RECEIVED': { color: '#1976d2', bgColor: '#bbdefb', icon: '📦' },
            'PATIENT_SIGNED': { color: '#388e3c', bgColor: '#c8e6c9', icon: '✍️' },
            'ARCHIVED': { color: '#7b1fa2', bgColor: '#e1bee7', icon: '📁' }
        };

        const stateNames = {
            'PENDING': '待签署',
            'NURSE_RECEIVED': '护士已收',
            'PATIENT_SIGNED': '患者已签',
            'ARCHIVED': '归档完成'
        };

        // 过滤有效状态
        const validStates = ['PENDING', 'NURSE_RECEIVED', 'PATIENT_SIGNED', 'ARCHIVED'];

        let html = '<div class="timeline">';

        history.forEach((transition, index) => {
            const toState = transition.to_state;
            const style = stateStyles[toState] || stateStyles['PENDING'];
            const isCompleted = validStates.indexOf(toState) < validStates.indexOf(currentState);
            const isCurrent = toState === currentState;

            // 连接线
            if (index < history.length - 1) {
                html += `<div class="timeline-line" style="background: ${isCompleted ? style.color : '#e0e0e0'}"></div>`;
            }

            // 时间线节点
            html += `
                <div class="timeline-item ${isCurrent ? 'current' : ''}">
                    <div class="timeline-icon" style="background: ${style.bgColor}; color: ${style.color}">
                        ${isCompleted ? '✓' : style.icon}
                    </div>
                    <div class="timeline-content">
                        <div class="timeline-state" style="color: ${style.color}">
                            ${stateNames[toState] || toState}
                            ${isCurrent ? '<span class="current-tag">当前</span>' : ''}
                        </div>
                        <div class="timeline-time">${this.formatTime(transition.timestamp)}</div>
                        ${transition.operator ? `<div class="timeline-operator">操作人: ${transition.operator}</div>` : ''}
                    </div>
                </div>
            `;
        });

        html += '</div>';

        // 添加时间线样式
        this.injectStyles();

        container.innerHTML = html;
    },

    /**
     * 格式化时间
     */
    formatTime(timestamp) {
        if (!timestamp) return '-';
        const date = new Date(timestamp);
        const now = new Date();
        const diff = now - date;

        // 1分钟内
        if (diff < 60000) return '刚刚';
        // 1小时内
        if (diff < 3600000) return `${Math.floor(diff / 60000)} 分钟前`;
        // 24小时内
        if (diff < 86400000) return `${Math.floor(diff / 3600000)} 小时前`;
        // 超过24小时显示日期
        return date.toLocaleString('zh-CN', {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit'
        });
    },

    /**
     * 注入必要的CSS样式
     */
    injectStyles() {
        if (document.getElementById('timeline-styles')) return;

        const styles = document.createElement('style');
        styles.id = 'timeline-styles';
        styles.textContent = `
            .timeline {
                position: relative;
                padding-left: 30px;
            }
            .timeline-item {
                position: relative;
                padding-bottom: 24px;
                display: flex;
                align-items: flex-start;
            }
            .timeline-item:last-child {
                padding-bottom: 0;
            }
            .timeline-icon {
                position: absolute;
                left: -38px;
                width: 28px;
                height: 28px;
                border-radius: 50%;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 14px;
                z-index: 1;
            }
            .timeline-item.current .timeline-icon {
                box-shadow: 0 0 0 4px rgba(25, 118, 210, 0.2);
            }
            .timeline-line {
                position: absolute;
                left: -27px;
                top: 28px;
                width: 2px;
                height: calc(100% - 8px);
            }
            .timeline-content {
                flex: 1;
            }
            .timeline-state {
                font-size: 16px;
                font-weight: 600;
                margin-bottom: 4px;
            }
            .timeline-time {
                font-size: 13px;
                color: #999;
                margin-bottom: 2px;
            }
            .timeline-operator {
                font-size: 13px;
                color: #666;
            }
            .current-tag {
                display: inline-block;
                margin-left: 8px;
                padding: 2px 8px;
                background: #1976d2;
                color: white;
                border-radius: 10px;
                font-size: 11px;
                font-weight: normal;
            }
        `;
        document.head.appendChild(styles);
    }
};

// 导出给外部使用
if (typeof module !== 'undefined' && module.exports) {
    module.exports = Timeline;
}