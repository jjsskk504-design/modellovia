-- BFC(London Fashion Week)는 PDF 대신 일정 페이지가 쓰는 공개 JSON을 읽으므로 설명 수정 (pypdf 불필요)
UPDATE collector_source SET method = 'json', base_url = 'https://londonfashionweek.co.uk/api/events',
  note = '공개 일정 페이지가 쓰는 JSON (londonfashionweek.co.uk/schedule)' WHERE source_key = 'bfc';
