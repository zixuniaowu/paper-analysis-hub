// 自动测试脚本
async function runTests() {
    console.log("=== 开始自动测试 ===");
    
    // 测试1: 检查初始加载
    console.log("\n测试1: 检查初始加载（80分过滤）");
    await new Promise(resolve => setTimeout(resolve, 2000)); // 等待页面加载
    
    const paperCards = document.querySelectorAll('.paper-card');
    console.log(`✓ 页面显示论文卡片数: ${paperCards.length}`);
    
    const totalCount = document.querySelector('[data-category="all"] .category-count');
    console.log(`✓ 侧边栏"全ての論文"显示: ${totalCount ? totalCount.textContent : '未找到'}`);
    
    const todoCount = document.querySelector('[data-status="todo"] .category-count');
    console.log(`✓ 侧边栏"未読リスト"显示: ${todoCount ? todoCount.textContent : '未找到'}`);
    
    // 测试2: 切换分数过滤
    console.log("\n测试2: 测试分数过滤切换");
    
    // 点击0分按钮（显示全部）
    const btn0 = Array.from(document.querySelectorAll('button')).find(btn => btn.textContent.includes('全て表示'));
    if (btn0) {
        btn0.click();
        await new Promise(resolve => setTimeout(resolve, 1500));
        const allCards = document.querySelectorAll('.paper-card');
        console.log(`✓ 切换到0分，显示论文数: ${allCards.length}`);
        const totalAfter0 = document.querySelector('[data-category="all"] .category-count');
        console.log(`  侧边栏更新为: ${totalAfter0 ? totalAfter0.textContent : '未找到'}`);
    }
    
    // 切换回80分
    const btn80 = Array.from(document.querySelectorAll('button')).find(btn => btn.textContent.includes('高品質'));
    if (btn80) {
        btn80.click();
        await new Promise(resolve => setTimeout(resolve, 1500));
        const highCards = document.querySelectorAll('.paper-card');
        console.log(`✓ 切换回80分，显示论文数: ${highCards.length}`);
        const totalAfter80 = document.querySelector('[data-category="all"] .category-count');
        console.log(`  侧边栏更新为: ${totalAfter80 ? totalAfter80.textContent : '未找到'}`);
    }
    
    // 测试3: 检查分类统计
    console.log("\n测试3: 检查分类统计");
    const categories = ['agent-framework', 'multimodal-generation', 'computer-vision', 'nlp-language'];
    categories.forEach(cat => {
        const elem = document.querySelector(`[data-category="${cat}"] .category-count`);
        if (elem && elem.textContent !== '0') {
            console.log(`✓ ${cat}: ${elem.textContent}篇`);
        }
    });
    
    // 测试4: 检查月份统计
    console.log("\n测试4: 检查月份统计");
    const months = document.querySelectorAll('[data-time] .category-count');
    let hasMonthData = false;
    months.forEach((elem, i) => {
        if (elem.textContent !== '0') {
            hasMonthData = true;
            const monthElem = elem.closest('[data-time]');
            if (monthElem) {
                console.log(`✓ ${monthElem.dataset.time}: ${elem.textContent}篇`);
            }
        }
    });
    
    console.log("\n=== 测试完成 ===");
    
    // 返回测试结果
    return {
        paperCardsCount: paperCards.length,
        totalCount: totalCount ? totalCount.textContent : '0',
        todoCount: todoCount ? todoCount.textContent : '0',
        hasMonthData: hasMonthData
    };
}

// 执行测试
runTests().then(results => {
    console.log("\n测试结果汇总:", results);
    
    // 检查是否符合预期
    if (results.paperCardsCount == 61 && results.totalCount == '61' && results.todoCount == '61') {
        console.log("✅ 所有测试通过！");
    } else {
        console.log("❌ 存在问题，需要修复");
        console.log(`  预期: 卡片61个，总数61，未读61`);
        console.log(`  实际: 卡片${results.paperCardsCount}个，总数${results.totalCount}，未读${results.todoCount}`);
    }
});