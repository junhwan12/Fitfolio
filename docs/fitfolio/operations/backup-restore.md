# DB와 사진의 백업과 복구

PostgreSQL 데이터는 `fitfolio_db_data`, 옷 사진은 `fitfolio_photos` 볼륨에 있다. DB에는 사진의 파일 이름만 있으므로 **둘을 함께 백업**해야 한다. 볼륨은 컨테이너를 지워도 남지만 노트북이 고장 나거나 데이터를 잘못 지우면 함께 잃는다. 그래서 파일로 백업해 노트북 밖에도 둔다.

명령은 DB 컨테이너(fitfolio_db_1)가 켜진 상태에서 실행한다. 백업 파일에는 개인 데이터가 있으므로 저장소에 넣지 않는다.

## 백업

```bash
mkdir -p ~/backups && chmod 700 ~/backups
podman exec fitfolio_db_1 pg_dump -U fitfolio -Fc fitfolio > ~/backups/fitfolio-$(date +%F).dump
podman volume export fitfolio_photos -o ~/backups/photos-$(date +%F).tar
ls -lh ~/backups
```

명령이 실패해도 0바이트 파일이 생긴다. 크기를 확인한 뒤 외부 저장소에 복사하고, 동기화가 끝났는지 확인한다. 같은 날 다시 실행하면 그날의 파일을 덮어쓴다.

## 복구 시험

진짜 DB를 건드리지 않고 백업 파일이 쓸 만한지 확인한다. `파일`은 실제 이름으로 바꾼다.

```bash
podman exec fitfolio_db_1 createdb -U fitfolio restore_test
podman exec -i fitfolio_db_1 pg_restore -U fitfolio -d restore_test < ~/backups/파일.dump
podman exec fitfolio_db_1 psql -U fitfolio -d restore_test -c "SELECT count(*) FROM clothes;"
podman exec fitfolio_db_1 dropdb -U fitfolio restore_test
```

## 실제 복구

**현재 데이터가 백업 시점의 내용으로 바뀐다.** 가능하면 지금 상태를 다른 이름으로 먼저 백업하고, 복구 시험을 통과한 파일만 사용한다.

```bash
podman exec -i fitfolio_db_1 pg_restore -U fitfolio -d fitfolio --clean --if-exists --single-transaction < ~/backups/파일.dump
podman exec fitfolio_db_1 psql -U fitfolio -c "SELECT count(*) FROM clothes;"
```

`--single-transaction`을 쓰면 중간에 실패했을 때 모두 취소되어 기존 데이터가 남는다.

백업한 뒤에 만든 테이블이 있으면 그 테이블이 기존 테이블을 가리켜 복구가 거부될 수 있다. 백업 후 추가한 테이블을 먼저 지우고 복구한다. 예를 들어 `009_wear_items.sql`을 적용하기 전으로 되돌리려면 먼저 아래를 실행한다. **그 뒤에 기록한 코디와 착용 기록은 사라진다.**

```bash
podman exec fitfolio_db_1 psql -U fitfolio -c "DROP TABLE outfit_items, wear_items;"
```

사진은 볼륨에 다시 넣는다. 같은 이름의 파일은 덮어쓰고, 백업에 없는 파일은 지우지 않는다. 볼륨이 없으면 `podman-compose up -d`로 먼저 만든다.

```bash
podman volume import fitfolio_photos ~/backups/파일.tar
```

## 시험 기록

| 날짜 | 내용 | 결과 |
|---|---|---|
| 2027-01-01 | 빈 연습용 DB에 복구 | 127벌 복구 |
| 2027-01-01 | 연습용 DB의 옷을 모두 지운 뒤 복구 | 127벌 복구 |
| 2027-01-02 | 임시 DB에 `009`를 적용한 뒤 이전 구조로 복구 | 127벌, 착용 기록 1건 복구 |

## 한계

- 수동 백업이라 마지막 백업 이후의 변경은 잃는다.
- 새 컴퓨터에서 처음부터 복구하는 것은 아직 시험하지 않았다.
- 오래된 백업을 자동으로 지우지 않는다.
