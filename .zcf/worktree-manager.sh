#!/bin/bash
# Git Worktree Manager for Claude Code Projects
# 用法: ./worktree-manager.sh [command] [args]

set -e

# 配置
PROJECT_NAME="$(basename "$(pwd)")"
WORKTREE_BASE="../.zcf/${PROJECT_NAME}"
COLOR_RESET="\033[0m"
COLOR_GREEN="\033[32m"
COLOR_BLUE="\033[34m"
COLOR_YELLOW="\033[33m"
COLOR_RED="\033[31m"

# 帮助信息
show_help() {
    cat << EOF
Git Worktree Manager - Claude Code 项目管理

用法: ./worktree-manager.sh [command] [args]

命令:
    create <branch-name>    创建新的 worktree 和分支
    add <branch>            为现有分支创建 worktree
    list                    列出所有 worktree
    remove <worktree-path>  删除指定的 worktree
    clean                   删除所有已完成任务的 worktree
    prune                   清理无效的 worktree
    help                    显示此帮助信息

示例:
    ./worktree-manager.sh create feature/new-ui
    ./worktree-manager.sh add main
    ./worktree-manager.sh list
    ./worktree-manager.sh remove ../.zcf/openmanus/feature-new-ui
    ./worktree-manager.sh clean

配置:
    Worktree 基础目录: $WORKTREE_BASE

EOF
}

# 创建 worktree 基础目录
ensure_base_dir() {
    if [ ! -d "$WORKTREE_BASE" ]; then
        mkdir -p "$WORKTREE_BASE"
        echo -e "${COLOR_GREEN}✓ 创建 worktree 基础目录: $WORKTREE_BASE${COLOR_RESET}"
    fi
}

# 创建新的 worktree 和分支
create_worktree() {
    local branch_name="$1"
    if [ -z "$branch_name" ]; then
        echo -e "${COLOR_RED}错误: 请提供分支名称${COLOR_RESET}"
        exit 1
    fi

    ensure_base_dir

    # 将分支名中的目录转换为有效的路径
    local worktree_path="${WORKTREE_BASE}/${branch_name}"

    echo -e "${COLOR_BLUE}创建新的 worktree 和分支: $branch_name${COLOR_RESET}"

    git worktree add -b "$branch_name" "$worktree_path"

    if [ $? -eq 0 ]; then
        echo -e "${COLOR_GREEN}✓ Worktree 创建成功!${COLOR_RESET}"
        echo -e "  路径: ${COLOR_GREEN}${worktree_path}${COLOR_RESET}"
        echo -e "  分支: ${COLOR_GREEN}${branch_name}${COLOR_RESET}"
        echo ""
        echo -e "${COLOR_YELLOW}提示: 使用以下命令切换到新的 worktree:${COLOR_RESET}"
        echo -e "  cd ${worktree_path}"
    fi
}

# 为现有分支添加 worktree
add_worktree() {
    local branch="$1"
    if [ -z "$branch" ]; then
        echo -e "${COLOR_RED}错误: 请提供分支名称${COLOR_RESET}"
        exit 1
    fi

    ensure_base_dir

    local worktree_path="${WORKTREE_BASE}/${branch}"

    echo -e "${COLOR_BLUE}为分支 '$branch' 创建 worktree${COLOR_RESET}"

    git worktree add "$worktree_path" "$branch"

    if [ $? -eq 0 ]; then
        echo -e "${COLOR_GREEN}✓ Worktree 创建成功!${COLOR_RESET}"
        echo -e "  路径: ${COLOR_GREEN}${worktree_path}${COLOR_RESET}"
        echo -e "  分支: ${COLOR_GREEN}${branch}${COLOR_RESET}"
    fi
}

# 列出所有 worktree
list_worktree() {
    echo -e "${COLOR_BLUE}活跃的 Git Worktrees:${COLOR_RESET}"
    echo ""

    git worktree list | while read -r line; do
        local path=$(echo "$line" | awk '{print $1}')
        local branch=$(echo "$line" | awk '{print $2}')
        local commit=$(echo "$line" | awk '{print $3}')

        if [ "$path" = "$(pwd)" ]; then
            echo -e "${COLOR_GREEN}● ${path}${COLOR_RESET} ${COLOR_YELLOW}[主工作目录]${COLOR_RESET}"
        else
            echo -e "${COLOR_GREEN}  ${path}${COLOR_RESET}"
        fi

        if [ ! -z "$branch" ]; then
            echo -e "  ${COLOR_BLUE}└─ 分支:${COLOR_RESET} ${branch}"
        fi

        if [ ! -z "$commit" ]; then
            echo -e "  ${COLOR_BLUE}└─ 提交:${COLOR_RESET} ${commit:0:8}"
        fi
        echo ""
    done
}

# 删除指定的 worktree
remove_worktree() {
    local worktree_path="$1"
    if [ -z "$worktree_path" ]; then
        echo -e "${COLOR_RED}错误: 请提供 worktree 路径${COLOR_RESET}"
        echo -e "使用 'list' 命令查看所有 worktree"
        exit 1
    fi

    # 检查路径是否在 worktree 列表中
    if ! git worktree list | grep -q "$worktree_path"; then
        echo -e "${COLOR_RED}错误: '$worktree_path' 不是一个有效的 worktree${COLOR_RESET}"
        exit 1
    fi

    echo -e "${COLOR_YELLOW}警告: 即将删除 worktree: $worktree_path${COLOR_RESET}"
    read -p "确认删除? (y/N): " -n 1 -r
    echo

    if [[ $REPLY =~ ^[Yy]$ ]]; then
        git worktree remove "$worktree_path"
        echo -e "${COLOR_GREEN}✓ Worktree 已删除${COLOR_RESET}"
    else
        echo -e "取消操作"
    fi
}

# 清理已完成的 worktree
clean_worktrees() {
    echo -e "${COLOR_BLUE}检查已完成任务的 worktree...${COLOR_RESET}"
    echo ""

    local found=false
    git worktree list | grep -v "$(pwd)" | while read -r line; do
        local path=$(echo "$line" | awk '{print $1}')

        if [ -d "$path" ]; then
            echo -e "${COLOR_YELLOW}发现 worktree: $path${COLOR_RESET}"
            echo -e "  要删除此 worktree，运行: git worktree remove $path"
            echo ""
            found=true
        fi
    done

    if [ "$found" = false ]; then
        echo -e "${COLOR_GREEN}没有发现额外的 worktree${COLOR_RESET}"
    fi
}

# 清理无效的 worktree
prune_worktrees() {
    echo -e "${COLOR_BLUE}清理无效的 worktree...${COLOR_RESET}"
    git worktree prune
    echo -e "${COLOR_GREEN}✓ 清理完成${COLOR_RESET}"
}

# 主函数
main() {
    local command="$1"
    shift || true

    case "$command" in
        create)
            create_worktree "$@"
            ;;
        add)
            add_worktree "$@"
            ;;
        list)
            list_worktree
            ;;
        remove)
            remove_worktree "$@"
            ;;
        clean)
            clean_worktrees
            ;;
        prune)
            prune_worktrees
            ;;
        help|--help|-h|"")
            show_help
            ;;
        *)
            echo -e "${COLOR_RED}错误: 未知命令 '$command'${COLOR_RESET}"
            echo ""
            show_help
            exit 1
            ;;
    esac
}

main "$@"
