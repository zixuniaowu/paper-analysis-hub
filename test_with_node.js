const puppeteer = require('puppeteer');

async function testPage() {
    console.log('启动浏览器测试...');
    const browser = await puppeteer.launch({ headless: true });
    const page = await browser.newPage();
    
    try {
        // 访问页面
        await page.goto('http://localhost:8080/paper_research_hub.html', { waitUntil: 'networkidle2' });
        await page.waitForTimeout(3000); // 等待数据加载
        
        console.log('\n1. 初始状态测试 (80分过滤):');
        
        // 检查论文卡片数量
        const cardCount = await page.$$eval('.paper-card', cards => cards.length);
        console.log(`  论文卡片数: ${cardCount} (预期: 61)`);
        
        // 检查侧边栏统计
        const totalCount = await page.$eval('[data-category="all"] .category-count', el => el.textContent);
        console.log(`  侧边栏总数: ${totalCount} (预期: 61)`);
        
        const todoCount = await page.$eval('[data-status="todo"] .category-count', el => el.textContent);
        console.log(`  未读数量: ${todoCount} (预期: 61)`);
        
        // 测试分数切换
        console.log('\n2. 测试分数切换到0分:');
        
        // 点击"全て表示"按钮
        await page.click('button[onclick="setScoreThreshold(0)"]');
        await page.waitForTimeout(2000);
        
        const allCardCount = await page.$$eval('.paper-card', cards => cards.length);
        console.log(`  切换后卡片数: ${allCardCount} (预期: 886)`);
        
        const newTotalCount = await page.$eval('[data-category="all"] .category-count', el => el.textContent);
        console.log(`  侧边栏更新: ${newTotalCount} (预期: 886)`);
        
        // 切换回80分
        console.log('\n3. 切换回80分:');
        await page.click('button[onclick="setScoreThreshold(80)"]');
        await page.waitForTimeout(2000);
        
        const highCardCount = await page.$$eval('.paper-card', cards => cards.length);
        console.log(`  切换后卡片数: ${highCardCount} (预期: 61)`);
        
        const finalTotalCount = await page.$eval('[data-category="all"] .category-count', el => el.textContent);
        console.log(`  侧边栏更新: ${finalTotalCount} (预期: 61)`);
        
        console.log('\n✅ 测试完成');
        
    } catch (error) {
        console.error('测试失败:', error);
    }
    
    await browser.close();
}

testPage();