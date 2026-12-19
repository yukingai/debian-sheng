import os
import struct
import sys

SPARSE_HEADER_MAGIC = 0xED26FF3A
CHUNK_TYPE_RAW = 0xCAC1
CHUNK_TYPE_DONT_CARE = 0xCAC3
BLK_SZ = 4096
MAX_RAW_BLOCKS = 8192  # 32 MB per RAW chunk

def convert(src_path: str, dst_path: str) -> None:
    file_size = os.path.getsize(src_path)
    if file_size % BLK_SZ != 0:
        raise ValueError(f"Input size {file_size} is not a multiple of {BLK_SZ}")
    total_blks = file_size // BLK_SZ
    zero_blk = b"\x00" * BLK_SZ

    chunks = 0
    raw_blks_written = 0
    skip_blks_written = 0

    with open(src_path, "rb") as fin, open(dst_path, "wb") as fout:
        # Placeholder 28-byte sparse header
        fout.write(b"\x00" * 28)

        raw_buf = bytearray()
        raw_cnt = 0
        skip_cnt = 0

        def flush_raw():
            nonlocal chunks, raw_cnt, raw_blks_written
            if raw_cnt > 0:
                fout.write(struct.pack("<HHII", CHUNK_TYPE_RAW, 0, raw_cnt, 12 + len(raw_buf)))
                fout.write(raw_buf)
                raw_buf.clear()
                raw_blks_written += raw_cnt
                raw_cnt = 0
                chunks += 1

        def flush_skip():
            nonlocal chunks, skip_cnt, skip_blks_written
            if skip_cnt > 0:
                fout.write(struct.pack("<HHII", CHUNK_TYPE_DONT_CARE, 0, skip_cnt, 12))
                skip_blks_written += skip_cnt
                skip_cnt = 0
                chunks += 1

        # Read 4MB (1024 blocks) at a time for speed
        batch_size = BLK_SZ * 1024
        while True:
            data = fin.read(batch_size)
            if not data:
                break
            mv = memoryview(data)
            n_blks = len(data) // BLK_SZ
            for i in range(n_blks):
                blk = mv[i * BLK_SZ : (i + 1) * BLK_SZ]
                if blk == zero_blk:
                    if raw_cnt > 0:
                        flush_raw()
                    skip_cnt += 1
                else:
                    if skip_cnt > 0:
                        flush_skip()
                    raw_buf.extend(blk)
                    raw_cnt += 1
                    if raw_cnt >= MAX_RAW_BLOCKS:
                        flush_raw()

        flush_raw()
        flush_skip()

        assert raw_blks_written + skip_blks_written == total_blks

        # Rewrite sparse header
        fout.seek(0)
        hdr = struct.pack(
            "<IHHHHIIII",
            SPARSE_HEADER_MAGIC,
            1,  # major_version
            0,  # minor_version
            28, # file_hdr_sz
            12, # chunk_hdr_sz
            BLK_SZ,
            total_blks,
            chunks,
            0,  # image_checksum
        )
        fout.write(hdr)

    out_size = os.path.getsize(dst_path)
    print(f"Done: {src_path} ({file_size} B) -> {dst_path} ({out_size} B)")
    print(f"Total blocks: {total_blks}, RAW blocks: {raw_blks_written}, DONT_CARE blocks: {skip_blks_written}, Chunks: {chunks}")

if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
