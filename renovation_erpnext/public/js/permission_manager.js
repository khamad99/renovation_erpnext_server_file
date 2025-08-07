let check_page_rady = setInterval(()=>{
    if (typeof cur_page.page.permission_engine !== "undefined") {
        cur_page.page.permission_engine.rights.push("recursive_delete")
        clearInterval(check_page_rady)
    }
}, 500)