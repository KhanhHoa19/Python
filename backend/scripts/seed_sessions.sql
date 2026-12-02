-- Demo listening history for the statistics, streak and badge screens (sessions cannot be back-dated through the API).
-- Run ONCE against the demo database:
--   docker exec -i studylab-mysql sh -c 'mysql -ustudylab -p"$MYSQL_PASSWORD" studylab_audiobook' < backend/scripts/seed_sessions.sql
-- khanhhoa36 (user 2): a listening session every day for the last 8 days, today included (reaches the 30-minute goal).
-- xuanhai18 (user 3): two sessions, three days ago and yesterday.
INSERT INTO reading_sessions (book_id, user_id, start_time, end_time, duration_seconds, sentences_read, words_read)
SELECT b.id, 2, ts.t, ts.t + INTERVAL ts.s SECOND, ts.s, ts.s DIV 9, ts.s * 25 DIV 10
FROM (
  SELECT NOW() - INTERVAL 0 DAY - INTERVAL 2 HOUR AS t, 2100 AS s UNION ALL
  SELECT NOW() - INTERVAL 1 DAY, 1500 UNION ALL SELECT NOW() - INTERVAL 2 DAY, 900 UNION ALL
  SELECT NOW() - INTERVAL 3 DAY, 1800 UNION ALL SELECT NOW() - INTERVAL 4 DAY, 1200 UNION ALL
  SELECT NOW() - INTERVAL 5 DAY, 2400 UNION ALL SELECT NOW() - INTERVAL 6 DAY, 600 UNION ALL
  SELECT NOW() - INTERVAL 7 DAY, 1650
) ts JOIN books b ON b.title = 'Vụ Án Chiếc Đồng Hồ Ngưng Chạy';
INSERT INTO reading_sessions (book_id, user_id, start_time, end_time, duration_seconds, sentences_read, words_read)
SELECT b.id, 3, ts.t, ts.t + INTERVAL ts.s SECOND, ts.s, ts.s DIV 9, ts.s * 25 DIV 10
FROM (SELECT NOW() - INTERVAL 3 DAY AS t, 1200 AS s UNION ALL SELECT NOW() - INTERVAL 1 DAY, 900) ts
JOIN books b ON b.title = 'Trí Tuệ Nhân Tạo Cho Mọi Nhà';
