$(document).ready(function () {
  const openIcon = document.getElementById("openOrClose");
  const navMenu = document.getElementById("the-nav-menu");

  function lockPageScroll() {
    document.documentElement.style.overflow = "hidden";
    document.body.style.overflow = "hidden";
  }

  function unlockPageScroll() {
    document.documentElement.style.overflow = "";
    document.body.style.overflow = "";
  }

  const allNavbarLinks = document.querySelectorAll("#the-nav-menu a");
  let navbarLinksTotalCount = allNavbarLinks.length;

  openIcon.addEventListener("click", function () {
    currentIcon = this.className;
    if (currentIcon == "fa fa-bars") {
      this.classList = "fa fa-times";
      navMenu.classList.add("active");
      lockPageScroll();
    } else {
      this.classList = "fa fa-bars";
      navMenu.classList.remove("active");
      unlockPageScroll();
    }
  });

  for (let i = 0; i < navbarLinksTotalCount; i++) {
    allNavbarLinks[i].classList.remove("active");
    const link = allNavbarLinks[i];
    link.addEventListener("click", function () {
      openIcon.className = "fa fa-bars";
      navMenu.classList.remove("active");
      unlockPageScroll();
    });
  }

  const helpTrigger = document.querySelector(".nav-help-trigger");
  const helpMenu = document.getElementById("nav-help-menu");

  if (helpTrigger && helpMenu) {
    helpTrigger.addEventListener("click", function (e) {
      e.stopPropagation();

      const isOpen = this.getAttribute("aria-expanded") === "true";

      this.setAttribute("aria-expanded", String(!isOpen));
      helpMenu.classList.toggle("is-open", !isOpen);
    });

    document.addEventListener("click", function (e) {
      if (!e.target.closest(".nav-help")) {
        helpTrigger.setAttribute("aria-expanded", "false");
        helpMenu.classList.remove("is-open");
      }
    });
  }

  $("#the-nav-menu a.active").removeClass("active");
  $('#the-nav-menu a[href="' + location.pathname + '"]').addClass("active");

  $("#followers").addClass("active").attr("aria-selected", "true");

  $("#followings").removeClass("active").attr("aria-selected", "false");

  $("#flwr_div").prop("hidden", false);
  $("#flwng_div").prop("hidden", true);

  $("#followers").on("click", function () {
    $(this).addClass("active").attr("aria-selected", "true");

    $("#followings").removeClass("active").attr("aria-selected", "false");

    $("#flwr_div").prop("hidden", false);
    $("#flwng_div").prop("hidden", true);
  });

  $("#followings").on("click", function () {
    $(this).addClass("active").attr("aria-selected", "true");

    $("#followers").removeClass("active").attr("aria-selected", "false");

    $("#flwr_div").prop("hidden", true);
    $("#flwng_div").prop("hidden", false);
  });

  $("#profile").addClass("active").attr("aria-selected", "true");
  $("#feed").removeClass("active").attr("aria-selected", "false");

  $("#profile-edit").show();
  $("#home-feed").hide();

  $("#profile").click(function () {
    $("#profile").addClass("active").attr("aria-selected", "true");
    $("#feed").removeClass("active").attr("aria-selected", "false");

    $("#home-feed").hide();
    $("#profile-edit").show();
  });

  $("#feed").click(function () {
    $("#feed").addClass("active").attr("aria-selected", "true");
    $("#profile").removeClass("active").attr("aria-selected", "false");

    $("#profile-edit").hide();
    $("#home-feed").show();
  });

  $("#paint_comments").addClass("active");
  $("#comments").show();
  $("#add_comment").hide();
  $("#add_try").hide();
  $("#tries").hide();

  $("#tried").click(function () {
    $("#tried").addClass("active");
    $("#paint_comments").removeClass("active");
    $("#show_inp").removeClass("active");
    $("#tries").show();
    $("#comments").hide();
    $("#add_comment").hide();
    $("#add_try").hide();
  });

  $("#paint_comments").click(function () {
    $("#paint_comments").addClass("active");
    $("#tried").removeClass("active");
    $("#show_inp").removeClass("active");
    $("#comments").show();
    $("#tries").hide();
    $("#add_comment").hide();
    $("#add_try").hide();
  });

  $("#show_inp").click(function () {
    $("#show_inp").addClass("active");
    $("#tried").removeClass("active");
    $("#paint_comments").removeClass("active");
    $("#comments").hide();
    $("#tries").hide();
    $("#add_comment").show();
    $("#add_try").hide();
  });

  $(".add_pho").click(function () {
    $("#add_try").show();
    $("#show_inp").removeClass("active");
    $("#tried").removeClass("active");
    $("#paint_comments").removeClass("active");
    $("#comments").hide();
    $("#tries").hide();
    $("#add_comment").hide();
  });

  $("#message_div").hide();

  $("#send_button").click(function () {
    $("#message_div").fadeToggle();
  });

  $("#unread_but").addClass("active");
  $("#unread_filter_section").show();
  $("#all_filter_section").hide();
  $("#read_filter_section").hide();

  $(".carousel-item").eq(0).addClass("active");
});
