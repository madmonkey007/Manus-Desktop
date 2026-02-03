// 临时调试版本：简化 renderResults
function renderResults() {
    console.log('[DEBUG] renderResults 开始');

    try {
        const convo = el('#chat-messages');
        if (!convo) {
            console.warn('[DEBUG] 没有找到 #chat-messages 元素');
            return;
        }

        const s = state.sessions.find(x => x.id === state.activeId);
        if (!s) {
            console.warn('[DEBUG] 没有找到活动会话');
            return;
        }

        // 清空容器
        convo.innerHTML = '';

        // 显示基本信息
        const debugInfo = document.createElement('div');
        debugInfo.className = 'p-4 bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg';
        debugInfo.innerHTML = `
            <h3 class="font-bold mb-2">调试信息</h3>
            <p>会话ID: ${s.id}</p>
            <p>工具事件数量: ${s.toolEvents?.length || 0}</p>
            <p>生成文件数量: ${s.generatedFiles?.length || 0}</p>
            <p>有回复: ${!!s.response}</p>
        `;
        convo.appendChild(debugInfo);

        // 只显示事件类型统计
        if (s.toolEvents && s.toolEvents.length > 0) {
            const stats = {};
            s.toolEvents.forEach(ev => {
                stats[ev.type] = (stats[ev.type] || 0) + 1;
            });

            const statsDiv = document.createElement('div');
            statsDiv.className = 'p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg mt-2';
            statsDiv.innerHTML = `
                <h4 class="font-bold mb-2">事件类型统计</h4>
                <pre>${JSON.stringify(stats, null, 2)}</pre>
            `;
            convo.appendChild(statsDiv);
        }

        console.log('[DEBUG] renderResults 完成');
    } catch (error) {
        console.error('[DEBUG] renderResults 出错:', error);
    }
}

// 替换原有的 renderResults
console.log('[DEBUG] 已加载调试版本的 renderResults');
