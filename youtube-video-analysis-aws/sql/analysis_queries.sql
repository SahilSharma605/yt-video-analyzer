-- YouTube Video Analysis - Amazon Athena Queries
-- Suggested analytics table: youtube_analytics_db.youtube_video_analytics
-- Change the database/table name below if you used different Glue job arguments.

-- 1) Top video categories by total views
SELECT
    category_title,
    COUNT(*) AS trending_records,
    SUM(views) AS total_views
FROM youtube_analytics_db.youtube_video_analytics
GROUP BY category_title
ORDER BY total_views DESC
LIMIT 10;

-- 2) Top channels by total views
SELECT
    channel_title,
    COUNT(*) AS trending_records,
    SUM(views) AS total_views
FROM youtube_analytics_db.youtube_video_analytics
GROUP BY channel_title
ORDER BY total_views DESC
LIMIT 10;

-- 3) Average engagement rate by category
-- Engagement rate = (likes + comments) / views * 100
SELECT
    category_title,
    ROUND(
        AVG(
            CASE
                WHEN views > 0
                THEN (CAST(likes AS DOUBLE) + CAST(comment_count AS DOUBLE)) / views * 100
                ELSE NULL
            END
        ),
        2
    ) AS avg_engagement_rate_pct
FROM youtube_analytics_db.youtube_video_analytics
GROUP BY category_title
ORDER BY avg_engagement_rate_pct DESC;

-- 4) Regional comparison of views and engagement
SELECT
    region,
    COUNT(*) AS trending_records,
    SUM(views) AS total_views,
    ROUND(AVG(CAST(views AS DOUBLE)), 0) AS avg_views,
    ROUND(AVG(CAST(likes AS DOUBLE)), 0) AS avg_likes
FROM youtube_analytics_db.youtube_video_analytics
GROUP BY region
ORDER BY total_views DESC;

-- 5) Most-liked trending videos
SELECT
    title,
    channel_title,
    category_title,
    region,
    views,
    likes,
    comment_count
FROM youtube_analytics_db.youtube_video_analytics
ORDER BY likes DESC
LIMIT 20;
